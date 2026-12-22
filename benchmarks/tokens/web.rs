use axum::{routing::get, Json, Router};
use serde_json::{json, Value};

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/", get(|| async { "<h1>Hello</h1><p>Welcome</p>" }))
        .route("/about", get(|| async { "<h1>About</h1><p>Me</p>" }))
        .route("/api", get(|| async { Json(json!({"ok": true})) }));
    let listener = tokio::net::TcpListener::bind("0.0.0.0:8080").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
