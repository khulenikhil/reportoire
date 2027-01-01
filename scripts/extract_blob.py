# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "boto3>=1.45.11",
#     "requests>=2.34.2",
# ]
# ///

import argparse
import logging
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import boto3
import requests
from botocore.exceptions import BotoCoreError, ClientError

logger = logging.getLogger(
    "extract_blob",
)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %r %Z",
)


class ExtractBlobError(Exception):
    """Downloading the GH Archive blob or uploading it to bucket failed."""


def get_gharchive_blob(
    date: str | None,
    bucket: str,
) -> None:
    if not bucket:
        raise ValueError("bucket must not be empty")

    if not date:
        logger.debug("Date not provided, setting default to current date.")
        date = datetime.now(ZoneInfo("UTC")).strftime("%Y-%m-%d")
    try:
        parsed_date = datetime.strptime(date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(
            f"invalid date {date!r}: expected a date in YYYY-MM-DD format"
        ) from exc

    logger.debug("Initializing the s3 client")
    try:
        s3 = boto3.client("s3", region_name="auto")
    except BotoCoreError as exc:
        raise ExtractBlobError(f"failed to create the S3 client: {exc}") from exc

    logger.info("Extracting hourly event blobs and uploading to the bucket")
    for hour in range(0, 24):
        URL = f"https://data.gharchive.org/{date}-{hour}.json.gz"
        year, month, day = parsed_date.strftime("%Y-%m-%d").split("-")
        blob_key = f"{year}/{month}/{day}/{hour}.json.gz"

        logger.info(f"Blob will be stored here: s3://{bucket}/{blob_key}")
        logger.info(f"Date: {date}")
        logger.info(f"Hour: {hour}")
        logger.info(f"URL: {URL}")
        try:
            with requests.get(
                URL,
                stream=True,
                timeout=30,
            ) as response:
                response.raise_for_status()
                response.raw.decode_content = True
                try:
                    s3.upload_fileobj(
                        Fileobj=response.raw,
                        Bucket=bucket,
                        Key=blob_key,
                    )
                except ClientError as exc:
                    error = exc.response.get("Error", {})
                    detail = error.get("Message", error.get("Code", str(exc)))
                    raise ExtractBlobError(
                        f"failed to upload to s3://{bucket}/{blob_key}: {detail}"
                    ) from exc
                except BotoCoreError as exc:
                    raise ExtractBlobError(
                        f"failed to upload to s3://{bucket}/{blob_key}: {exc}"
                    ) from exc
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else "unknown"
            raise ExtractBlobError(
                f"GH Archive request for {URL} failed (HTTP {status}): {exc}"
            ) from exc
        except requests.RequestException as exc:
            raise ExtractBlobError(f"failed to download {URL}: {exc}") from exc
        logger.info(f"Stored blob at s3://{bucket}/{blob_key}")


def main() -> int:
    parser = argparse.ArgumentParser("extract_blob")
    parser.add_argument(
        "--bucket",
        help="Name of the bucket. [Required]",
        required=True,
    )
    parser.add_argument(
        "--date",
        help="The gharchive records from this date will be loaded into the raw bucket [Default: current date]",
    )
    parser.add_argument(
        "--log-level",
        metavar="LOGLEVEL",
        type=str.upper,
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Log level. Supported values: DEBUG, INFO, WARNING, ERROR, CRITICAL. [Default: INFO]",
        default="INFO",
    )
    args = parser.parse_args()
    logger.setLevel(args.log_level)

    try:
        logger.info("Downloading data from gharchive.org API")
        get_gharchive_blob(
            date=args.date,
            bucket=args.bucket,
        )
    except (ExtractBlobError, ValueError) as exc:
        logger.error(str(exc))
        return 1
    except KeyboardInterrupt:
        logger.warning("Interrupted; aborting.")
        return 130

    logger.info("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
