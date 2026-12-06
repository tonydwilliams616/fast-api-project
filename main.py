from fastapi import FastAPI
from pydantic import BaseModel, Field
from joblib import load

app = FastAPI()

bundle = load("iris-classifier.joblib")
species_names = bundle["target_names"]
model = bundle["model"]


class IrisFeatures(BaseModel):
    sepal_length: float = Field(gt=0.0, le=15.0)
    sepal_width: float = Field(gt=0.0, le=14.0)
    petal_length: float = Field(gt=0.0, le=14.0)
    petal_width: float = Field(gt=0.0, le=13.0)


class Prediction(BaseModel):
    model_version: str
    prediction: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/predict")
def predict(features: IrisFeatures) -> Prediction:
    row = [[
        features.sepal_length,
        features.sepal_width,
        features.petal_length,
        features.petal_width
    ]]
    class_index = model.predict(row)[0]
    species = species_names[class_index]

    return Prediction(model_version="local", prediction=species)
