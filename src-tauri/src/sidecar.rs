//! Spawns and owns the Python backend sidecar process (docs/ipc_protocol.md).

use std::collections::HashMap;
use std::path::PathBuf;
use std::process::Stdio;
use std::sync::Arc;
use std::time::Duration;

use tauri::{AppHandle, Emitter};
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};
use tokio::process::{Child, Command};
use tokio::sync::{mpsc, oneshot, Mutex};

use crate::events::BACKEND_CRASHED;
use crate::ipc::{route_incoming_line, IpcClient, PendingMap};

/// How long the backend may take to shut down by itself before it is killed.
const SHUTDOWN_TIMEOUT: Duration = Duration::from_secs(5);

/// The running backend process.
pub struct Sidecar {
    child: Child,
    stop_tx: oneshot::Sender<()>,
}

impl Sidecar {
    /// Close the backend's stdin and wait for it to exit. Killing it right away would
    /// skip its cleanup, which restores the USB selective suspend setting of Windows.
    pub async fn stop(mut self) {
        let _ = self.stop_tx.send(());
        if tokio::time::timeout(SHUTDOWN_TIMEOUT, self.child.wait())
            .await
            .is_err()
        {
            log::warn!("sidecar: backend did not exit in time, killing it");
            let _ = self.child.kill().await;
        }
    }
}

/// Dev-mode sidecar location: the project's `backend/` folder with its own venv,
/// resolved relative to the `src-tauri` crate directory (the cwd under `cargo tauri
/// dev`).
fn dev_python_command() -> (PathBuf, PathBuf, PathBuf) {
    let backend_dir = PathBuf::from("..").join("backend");
    let python_exe = backend_dir.join(".venv").join("Scripts").join("python.exe");
    let run_script = backend_dir.join("run.py");
    (backend_dir, python_exe, run_script)
}

/// Release-mode sidecar location: the folder with the frozen backend next to the app
/// binary. The installer (tauri.bundle.conf.json) and the Microsoft Store package
/// (build-store.ps1) both use this layout.
fn release_backend_exe() -> Result<PathBuf, String> {
    let exe_dir = std::env::current_exe()
        .map_err(|e| format!("failed to resolve current_exe: {}", e))?
        .parent()
        .ok_or_else(|| "current_exe has no parent directory".to_string())?
        .to_path_buf();
    Ok(exe_dir
        .join("cableroll-backend")
        .join("cableroll-backend.exe"))
}

/// Spawn the sidecar and wire up its stdio: a writer task drains outgoing JSON-RPC
/// requests to stdin, a reader task parses stdout lines into responses/notifications,
/// and stderr (the sidecar's own human-readable log) is forwarded into the Rust log.
///
/// Returns the `IpcClient` for issuing requests and the `Sidecar` handle so the caller
/// can stop the process on app exit.
pub async fn spawn_sidecar(app: AppHandle) -> Result<(IpcClient, Sidecar), String> {
    let (program, mut command) = if cfg!(debug_assertions) {
        let (backend_dir, python_exe, run_script) = dev_python_command();
        let mut cmd = Command::new(&python_exe);
        cmd.arg(&run_script).current_dir(&backend_dir);
        (python_exe, cmd)
    } else {
        let backend_exe = release_backend_exe()?;
        let mut cmd = Command::new(&backend_exe);
        // The frozen exe is built --console (required for stdio IPC - see
        // backend/BUILD.md), which otherwise pops a visible console window
        // alongside the app window since it's a real child process, not just
        // background stdio plumbing. stderr is already captured and forwarded
        // into the Rust log below, so the window itself has no debugging value -
        // only suppress it here (release), not in dev, in case seeing the raw
        // Python console output directly is useful while iterating.
        #[cfg(windows)]
        {
            const CREATE_NO_WINDOW: u32 = 0x08000000;
            cmd.creation_flags(CREATE_NO_WINDOW);
        }
        (backend_exe, cmd)
    };

    let mut child = command
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| {
            format!(
                "failed to spawn backend sidecar ({}): {}",
                program.display(),
                e
            )
        })?;

    let stdin = child.stdin.take().expect("sidecar stdin was not piped");
    let stdout = child.stdout.take().expect("sidecar stdout was not piped");
    let stderr = child.stderr.take().expect("sidecar stderr was not piped");

    let pending: PendingMap = Arc::new(Mutex::new(HashMap::new()));
    let (stdin_tx, mut stdin_rx) = mpsc::unbounded_channel::<String>();

    // Writer task: forward outgoing JSON-RPC lines to the sidecar's stdin. Ending the
    // task drops stdin, which tells the backend to shut down.
    let (stop_tx, mut stop_rx) = oneshot::channel::<()>();
    tokio::spawn(async move {
        let mut stdin = stdin;
        loop {
            let line = tokio::select! {
                _ = &mut stop_rx => break,
                line = stdin_rx.recv() => line,
            };
            let Some(line) = line else { break };
            if stdin.write_all(line.as_bytes()).await.is_err() {
                break;
            }
            if stdin.write_all(b"\n").await.is_err() {
                break;
            }
            if stdin.flush().await.is_err() {
                break;
            }
        }
    });

    // Reader task: parse stdout lines, resolve pending calls, forward notifications.
    {
        let pending = pending.clone();
        let app = app.clone();
        tokio::spawn(async move {
            let mut reader = BufReader::new(stdout).lines();
            loop {
                match reader.next_line().await {
                    Ok(Some(line)) => {
                        if let Some((event, data)) = route_incoming_line(&pending, &line).await {
                            let _ = app.emit(&event, data);
                        }
                    }
                    Ok(None) => {
                        log::warn!("sidecar: stdout closed, backend process likely exited");
                        let _ = app.emit(BACKEND_CRASHED, serde_json::json!({}));
                        break;
                    }
                    Err(e) => {
                        log::error!("sidecar: error reading stdout: {}", e);
                        break;
                    }
                }
            }
        });
    }

    // stderr is the sidecar's own log stream (human-readable), not protocol traffic.
    tokio::spawn(async move {
        let mut reader = BufReader::new(stderr).lines();
        while let Ok(Some(line)) = reader.next_line().await {
            log::info!("backend: {}", line);
        }
    });

    let ipc = IpcClient::new(stdin_tx, pending);
    Ok((ipc, Sidecar { child, stop_tx }))
}
