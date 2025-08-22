// const BASE_URL: &str = "https://en.wikipedia.org";
// const BASE_URL: &str = "http://localhost:5000";

pub async fn wiki_search(endpoint: &str, q: &str) -> Vec<String> {
    let url = format!(
        "{}/w/api.php?action=query&format=json&list=search&formatversion=2&srsearch={}",
        endpoint, q
    );
    let body = reqwest::get(url).await.unwrap().text().await.unwrap();
    let resp_json: serde_json::Value = serde_json::from_str(&body).unwrap();
    let results = &resp_json["query"]["search"];

    results
        .as_array()
        .unwrap()
        .iter()
        .map(|e| e["title"].as_str().unwrap().to_owned())
        .collect()
}

pub async fn wiki_summary(endpoint: &str, q: &str) -> String {
    let url = format!("{}/api/rest_v1/page/summary/{}", endpoint, q);
    let body = reqwest::get(url).await.unwrap().text().await.unwrap();
    let resp_json: serde_json::Value = serde_json::from_str(&body).unwrap();
    resp_json["extract"].as_str().unwrap().to_owned()
}

pub async fn wiki_quicklookup(endpoint: &str, q: &str) -> String {
    let articles = wiki_search(endpoint, q).await;

    if articles.len() == 0 {
        "{found_result: false}".to_owned()
    } else {
        let summary = wiki_summary(endpoint, &articles[0]).await;
        r#"{"found_result": true, "page": ""#.to_owned()
            + &articles[0]
            + r#"", "summary": ""#
            + &summary
            + r#""}"#
    }
}
