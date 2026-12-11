import argparse
import sys
from pathlib import Path

import uvicorn


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the public funding-radar website.")
    parser.add_argument("--host", default="0.0.0.0", help="Listen address; defaults to all LAN interfaces.")
    parser.add_argument("--port", default=8511, type=int)
    args = parser.parse_args()
    uvicorn.run("public_site.app:app", host=args.host, port=args.port, reload=False)
