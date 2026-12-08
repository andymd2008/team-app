from fastapi import FastAPI

app = FastAPI(title="Team App")


@app.get("/")
def root():
    return {"message": "Team App API is running"}


@app.get("/health")
def health():
    return {"status": "ok"}
