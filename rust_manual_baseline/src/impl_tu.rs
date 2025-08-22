use core::f64;
use std::cell::RefCell;
use std::error::Error;
use std::io::{stdout, Write};
use std::thread;
use std::time::{Duration, Instant};

use async_openai::config::OpenAIConfig;
use async_openai::error::OpenAIError;
use async_openai::types::{
    ChatCompletionRequestAssistantMessageArgs, ChatCompletionRequestMessage,
    ChatCompletionRequestSystemMessage, ChatCompletionRequestSystemMessageArgs,
    ChatCompletionRequestUserMessageArgs, ChatCompletionResponseStream,
};
use async_openai::{types::CreateChatCompletionRequestArgs, Client};
use futures::StreamExt;
use serde_json::json;
use tokio::sync::mpsc::{self, UnboundedReceiver, UnboundedSender};

use crate::openai::{self, gpt};
use crate::simple_shell::simple_shell;

use crate::utils::{concat_strings, iter_to_channel};

pub async fn tee(inp: UnboundedReceiver<char>, outp: UnboundedSender<char>) -> String {
    let fut = tokio::spawn(async move {
        let mut inp = inp;
        let outp = outp;
        let mut ret = String::new();
        while let Some(c) = inp.recv().await {
            ret.push(c);
            outp.send(c).unwrap();
        }
        ret
    });

    fut.await.unwrap()
}

pub fn gpt_tu_loop(
    openai_endpoint: String,
    wiki_endpoint: String,
    conv: Vec<ChatCompletionRequestMessage>,
    func_name: String,
    func_descr: String,
    func_params: serde_json::Value,
) -> UnboundedReceiver<char> {
    let (output_tx, output) = tokio::sync::mpsc::unbounded_channel::<char>();
    tokio::spawn(async move {
        let mut conv = conv;
        loop {
            let wiki_endpoint = wiki_endpoint.clone();
            eprintln!("A");
            let (content_stream, tool_arg_stream) = openai::gpt_tu_stream(
                openai_endpoint.clone(),
                conv.clone(),
                func_name.clone(),
                func_descr.clone(),
                func_params.clone(),
            );
            eprintln!("B");
            let tool_results_fut = tokio::spawn(async move {
                let mut tool_arg_stream = tool_arg_stream;
                let mut futs = Vec::new();
                while let Some(tool_arg) = tool_arg_stream.recv().await {
                    let wiki_endpoint = wiki_endpoint.clone();
                    futs.push(tokio::spawn(async move {
                        let json: serde_json::Value = serde_json::from_str(&tool_arg).unwrap();
                        crate::wiki_tools::wiki_quicklookup(
                            &wiki_endpoint,
                            json["topic"].as_str().unwrap(),
                        )
                        .await
                        // "ERROR".to_owned()
                    }));
                }
                let mut res = Vec::new();
                for fut in futs {
                    res.push(fut.await.unwrap());
                }
                res
            });
            eprintln!("C");
            let content = tee(content_stream, output_tx.clone()).await;
            eprintln!("D");
            let tool_results = tool_results_fut.await.unwrap();
            eprintln!("E");

            conv.push(
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(content)
                    .build()
                    .unwrap()
                    .into(),
            );
            if tool_results.len() == 0 {
                break;
            }
            for res in tool_results {
                conv.push(
                    ChatCompletionRequestSystemMessageArgs::default()
                        .content("Tool result: ".to_owned() + &res)
                        .build()
                        .unwrap()
                        .into(),
                );
            }
        }
    });
    output
}

pub fn fact_checker(
    openai_endpoint: String,
    wiki_endpoint: String,
    fact: &str,
) -> UnboundedReceiver<char> {
    let (output_tx, output) = tokio::sync::mpsc::unbounded_channel::<char>();
    let prompt = format!("You are a rigorous fact checker. First, explain your reasoning to me of why the fact is or is not true. Then, check *mutiple* key facts in your reasoning with Wikipedia. Is the following true? {}", fact);
    tokio::spawn(async move {
        let conv = [
            ChatCompletionRequestSystemMessageArgs::default()
                .content(openai::SYSTEM_PROMPT)
                .build()
                .unwrap()
                .into(),
            ChatCompletionRequestUserMessageArgs::default()
                .content(prompt)
                .build()
                .unwrap()
                .into(),
        ]
        .to_vec();
        let mut resp = gpt_tu_loop(
            openai_endpoint,
            wiki_endpoint,
            conv,
            "wikipedia_quick_lookup".to_owned(),
            "Get a quick summary of a topic from Wikipedia".to_owned(),
            json!({
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "The topic for which to get a quick summary from Wikipedia",
                    },
                },
                "required": ["topic"],
            }),
        );
        while let Some(c) = resp.recv().await {
            output_tx.send(c).unwrap();
        }
    });

    output
}

pub async fn run(
    openai_endpoint: String,
    wiki_endpoint: String,
    times: &mut Vec<Instant>,
) -> Result<(), Box<dyn Error>> {
    let facts = [
        "Maternal fluoxetine use contributes to autism.",
        "Lyon is the capital of France.",
        "Linux is the best operating system.",
        "There is a unique complete ordered field.",
        "Programmers struggle to write parallel code.",
    ];
    let fact_streams = facts
        .into_iter()
        .map(|fact| fact_checker(openai_endpoint.clone(), wiki_endpoint.clone(), fact));
    let mut fact_stream = concat_strings(iter_to_channel(fact_streams));

    let mut lock = stdout().lock();
    while let Some(c) = fact_stream.recv().await {
        times.push(Instant::now());
        write!(lock, "{}", c).unwrap();
        stdout().flush().unwrap();
    }

    Ok(())
}
