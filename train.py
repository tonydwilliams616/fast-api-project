from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from joblib import dump
from pathlib import Path
import boto3
import os

model_bucket = os.environ["MODEL_BUCKET"]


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


iris = load_iris()

print(f"feature names: {iris.feature_names}")
print(f"target names: {iris.target_names}")
print(f"data shape: {iris.data.shape}")

clf = LogisticRegression(random_state=16)

X = iris.data
y = iris.target

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=16, stratify=y)
clf.fit(X_train, y_train)

accuracy = clf.score(X_test, y_test)
print(f"test accuracy: {accuracy:.2%}")

model_path = Path('iris-classifier.joblib')
bundle = {"model": clf, "target_names": iris.target_names.tolist()}
dump(bundle, model_path)
print(f"saved model to {model_path}")

s3 = boto3.client('s3')
version = next_version(s3, bucket=model_bucket)
s3_key = f"models/{version}/{model_path.name}"
s3.upload_file(Filename=str(model_path),
               Bucket=model_bucket, Key=s3_key)

print(f"uploaded to s3://{model_bucket}/{s3_key}")
