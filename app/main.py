from fastapi import FastAPI

from app.routers import applications, auth, contacts, events

app = FastAPI(title="Job Tracker")
app.include_router(auth.router)
app.include_router(applications.router)
app.include_router(contacts.router)
app.include_router(events.router)


@app.get("/health")
def health():
    return {"status": "ok"}
