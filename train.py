from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from joblib import dump
from pathlib import Path
import boto3
import os
import subprocess
from datetime import datetime, timezone
import sklearn
import json
import logging

logger = logging.getLogger(__name__)


def next_version(s3, bucket: str) -> str:
    resp = s3.list_objects_v2(
        Bucket=bucket, Prefix="models/", Delimiter="/")
    prefixes = resp.get("CommonPrefixes", [])
    names = [p["Prefix"].removeprefix(
        "models/v").removesuffix("/") for p in prefixes]
    version_numbers = [int(n) for n in names if n.isdigit()]
    next_number = max(version_numbers, default=0) + 1
    version_string = f"v{next_number}"
    return version_string


def git_commit() -> str:
    result = subprocess.run(["git", "rev-parse", "HEAD"], check=True,
                            capture_output=True, text=True)
    return result.stdout.strip()


def git_dirty() -> bool:
    result = subprocess.run(
        ["git", "status", "--porcelain"], check=True, capture_output=True, text=True)
    return bool(result.stdout.strip())


def main() -> None:
    model_bucket = os.environ["MODEL_BUCKET"]
    iris = load_iris()
    logger.info(f"feature names: {iris.feature_names}")
    logger.info(f"target names: {iris.target_names}")
    logger.info(f"data shape: {iris.data.shape}")

    clf = LogisticRegression(random_state=16)

    X = iris.data
    y = iris.target

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=16, stratify=y)
    clf.fit(X_train, y_train)

    accuracy = clf.score(X_test, y_test)
    logger.info(f"test accuracy: {accuracy:.2%}")

    model_path = Path('iris-classifier.joblib')
    metadata_path = Path('metadata.json')
    bundle = {"model": clf, "target_names": iris.target_names.tolist()}
    dump(bundle, model_path)
    logger.info(f"saved model to {model_path}")

    s3 = boto3.client('s3')
    version = next_version(s3, bucket=model_bucket)
    s3_key = f"models/{version}/{model_path.name}"
    metadata_key = f"models/{version}/{metadata_path.name}"

    dirty = git_dirty()
    if dirty:
        logger.warning(
            "training with uncommitted changes, so git_commit may not match the code")

    metadata = {
        "version": version,
        "git_commit": git_commit(),
        "git_dirty": dirty,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "accuracy": round(accuracy, 4),
        "sklearn_version": sklearn.__version__
    }

    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    s3.upload_file(Filename=str(model_path),
                   Bucket=model_bucket, Key=s3_key)
    s3.upload_file(Filename=str(metadata_path),
                   Bucket=model_bucket, Key=metadata_key)

    logger.info(f"uploaded model to s3://{model_bucket}/{s3_key}")
    logger.info(f"uploaded metadata to s3://{model_bucket}/{metadata_key}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")

    logging.getLogger("botocore").setLevel(logging.WARNING)
    main()
