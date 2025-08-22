use core::f64;
use std::cell::RefCell;
use std::error::Error;
use std::io::{stdout, Write};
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

use crate::openai;
use crate::simple_shell::simple_shell;
use crate::utils::{concat_strings, iter_to_channel};

fn get_joke_prompt(topic: &str) -> String {
    "Tell me an elaborate joke about ".to_owned() + topic + "."
}

pub async fn run(openai_endpoint: String, times: &mut Vec<Instant>) -> Result<(), Box<dyn Error>> {
    let topics = ["dogs", "cats", "cows", "camels", "kangaroos"];
    let topic_streams = topics
        .into_iter()
        .map(|topic| openai::gpt_simple_stream(openai_endpoint.clone(), get_joke_prompt(topic)));

    let jokes = concat_strings(iter_to_channel(topic_streams));
    let mut pig_latin = crate::simple_shell::simple_shell("../opal_artifact/pig_latin.sh", jokes);
    let mut lock = stdout().lock();
    while let Some(c) = pig_latin.recv().await {
        times.push(Instant::now());
        write!(lock, "{}", c).unwrap();
        stdout().flush().unwrap();
    }

    Ok(())
}
