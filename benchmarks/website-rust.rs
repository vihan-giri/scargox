use axum::{
    extract::Query,
    http::StatusCode,
    response::{Html, IntoResponse},
    routing::get,
    Json, Router,
};
use serde::Serialize;
use std::collections::HashMap;

#[derive(Serialize)]
struct Api {
    ok: bool,
    language: &'static str,
}

async fn home() -> Html<String> {
    let name = "Vihan";
    Html(format!(
        "<h1>Hello from Cargox</h1><p>Welcome to {name}'s website.</p>\
         <p><a href='/about'>About</a> | \
         <a href='/hello?name=Vihan'>Say hello</a></p>"
    ))
}

async fn about() -> Html<&'static str> {
    Html("<h1>About</h1><p>This website is made in Cargox, \
          Vihan's own language.</p>")
}

async fn hello(Query(params): Query<HashMap<String, String>>) -> Html<String> {
    let who = params.get("name").map(String::as_str).unwrap_or("friend");
    Html(format!(
        "<h1>Hello, {who}!</h1>\
         <p>Change the name in the address: /hello?name=YourName</p>"
    ))
}

async fn api() -> Json<Api> {
    Json(Api { ok: true, language: "Cargox" })
}

async fn not_found() -> impl IntoResponse {
    (StatusCode::NOT_FOUND,
     Html("<h1>404 - Page not found</h1><p><a href='/'>Go home</a></p>"))
}

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/", get(home))
        .route("/about", get(about))
        .route("/hello", get(hello))
        .route("/api", get(api))
        .fallback(not_found);
    let listener = tokio::net::TcpListener::bind("0.0.0.0:8080")
        .await
        .unwrap();
    axum::serve(listener, app).await.unwrap();
}
