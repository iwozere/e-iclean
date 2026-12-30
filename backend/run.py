"""Local entrypoint for the CableRoll backend sidecar.

Started by the Tauri shell (or directly, for dev). Reads newline-delimited
JSON-RPC requests from stdin and writes responses/notifications to stdout,
per docs/ipc_protocol.md.
"""
import asyncio

from app.utils.app_dirs import move_former_data

if __name__ == "__main__":
    move_former_data()
    # Not at the top: this loads the settings and the logger, which use the data folder.
    from app.main import run_stdio_loop

    asyncio.run(run_stdio_loop())
