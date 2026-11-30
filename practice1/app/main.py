from fastapi import FastAPI

app = FastAPI(title="practice1")


@app.get("/health")
def health():
    return {"status": "ok"}
