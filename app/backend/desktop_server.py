"""Windows desktop-app entry point. Binds the API to loopback only."""

import os
import uvicorn
from main import app


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=int(os.getenv("EXPLAINDR_PORT", "8000")),
        log_level="warning",
    )
