use core::{f64, panic, str};
use std::cell::RefCell;
use std::error::Error;
use std::io::{stdout, ErrorKind, Write};
use std::thread;
use std::time::{Duration, Instant};

use async_openai::config::OpenAIConfig;
use async_openai::error::OpenAIError;
use async_openai::types::{
    ChatCompletionRequestSystemMessage, ChatCompletionRequestSystemMessageArgs,
    ChatCompletionRequestUserMessageArgs, ChatCompletionResponseStream,
};
use async_openai::{types::CreateChatCompletionRequestArgs, Client};
use futures::StreamExt;
use tokio::sync::mpsc::{self, UnboundedReceiver, UnboundedSender};

use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::process::Command;

use std::process::Stdio;

mod impl_me;
mod impl_scd;
mod impl_shell;
mod impl_stot;
mod impl_tu;
mod openai;
mod simple_shell;
mod utils;
mod wiki_tools;

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let times_capacity = 1000 * 1000;

    let benchmark = std::env::args().nth(1).expect("no benchmark given");
    let openai_endpoint = std::env::args().nth(2).expect("no gpt endpoint given");
    let wiki_endpoint = std::env::args().nth(3).expect("no wiki endpoint given");
    let cdm_endpoint = std::env::args().nth(4).expect("no cdm endpoint given");

    let t_start = Instant::now();
    let mut times = Vec::with_capacity(times_capacity);
    match benchmark.as_str() {
        "cityexcursions" => impl_me::run(openai_endpoint, &mut times).await.unwrap(),
        "texttospeech" => impl_shell::run(openai_endpoint, &mut times).await.unwrap(),
        "factcheck" => impl_tu::run(openai_endpoint, wiki_endpoint, &mut times)
            .await
            .unwrap(),
        "treeofthoughts" => impl_stot::run(openai_endpoint, &mut times).await.unwrap(),
        "jsondec" => impl_scd::run(cdm_endpoint, &mut times).await.unwrap(),
        _ => panic!("Nonexistent benchmark"),
    };

    let times_adusted: Vec<f64> = times
        .iter()
        .map(|t| ((*t - t_start).as_millis() as f64) / 1000.0)
        .collect();
    assert!(times.len() < times_capacity);

    let min = times_adusted.iter().fold(f64::INFINITY, |a, &b| a.min(b));
    let max = times_adusted
        .iter()
        .fold(f64::NEG_INFINITY, |a, &b| a.max(b));

    println!("");
    println!("TIMING_RESULT|{},{}", min, max);
    Ok(())
}
