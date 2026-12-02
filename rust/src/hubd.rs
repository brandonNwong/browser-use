//! Linux hub host for browser-use (`browser-use-hubd`).
//!
//! On macOS the menu-bar app hosts the loopback WebSocket/HTTP hub
//! in-process, and on Windows the tray app does. Linux has no native app,
//! so this tiny daemon owns the hub instead: it starts the Hub on
//! 127.0.0.1:19455 (or `$ORANGE_PORT`) and runs until terminated.
//!
//! The hub itself is pure Rust (tokio + hyper) with no platform
//! dependencies, so this binary is just a thin host around it. The shared
//! secret is loaded from `$ORANGE_SECRET` or `~/.orange-mcp/secret`,
//! exactly like the `browser-use` CLI.
//!
//! Run it directly, or as a systemd service (see `linux/`):
//!
//! ```sh
//! browser-use-hubd
//! ```

use browser_use::{
    hub::{resolve_port, Hub, HubOptions},
    secret,
};
use std::sync::Arc;

#[tokio::main]
async fn main() {
    let secret = secret::load_secret()
        .await
        .expect("load shared secret from ORANGE_SECRET or ~/.orange-mcp/secret");
    let port = resolve_port(None);

    let on_log: Arc<dyn Fn(&str) + Send + Sync> = Arc::new(|line: &str| {
        println!("[hub] {line}");
    });

    let hub = Hub::new(HubOptions {
        port,
        secret,
        on_log: Some(on_log),
        on_state: None,
    });

    let bound = hub.start().await.expect("bind hub on 127.0.0.1");
    println!("[hub] listening on ws://127.0.0.1:{bound}");

    // Wait for SIGINT (Ctrl-C) or SIGTERM (systemd stop).
    #[cfg(unix)]
    {
        use tokio::signal::unix::{signal, SignalKind};
        let mut sigterm = signal(SignalKind::terminate()).expect("SIGTERM handler");
        tokio::select! {
            _ = tokio::signal::ctrl_c() => {},
            _ = sigterm.recv() => {},
        }
    }
    #[cfg(not(unix))]
    {
        tokio::signal::ctrl_c().await.ok();
    }

    hub.stop().await;
    println!("[hub] stopped");
}
