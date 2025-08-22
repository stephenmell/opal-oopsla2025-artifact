use core::f64;
use std::cell::RefCell;
use std::collections::HashMap;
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
        let wiki_endpoint = wiki_endpoint.clone();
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

// const URL: &str = "http://localhost:5001/model";
pub async fn do_sample(cdm_endpoint: &str, q: &Vec<u32>) -> u32 {
    let client = reqwest::Client::new();
    let res = client.post(cdm_endpoint).json(&q).send().await.unwrap();
    let resp: serde_json::Value = res.json().await.unwrap();
    resp.as_array().unwrap()[0].as_i64().unwrap() as u32
}

pub fn constrained_decode(cdm_endpoint: String) -> UnboundedReceiver<char> {
    let PROMPT_TOKS: Vec<u32> = vec![
        48, 25, 5045, 1820, 468, 1160, 22514, 290, 642, 28999, 13, 1002, 5045, 1820, 36319, 262,
        22514, 21894, 1022, 262, 28999, 11, 703, 867, 857, 1123, 530, 651, 30, 198, 40386, 25,
        19779, 6259, 1298, 366, 14967, 1820, 1600, 366, 15252, 1298, 366, 18040, 1600, 366, 8344,
        48137, 1298, 366, 4871, 9830, 1600, 366, 22510, 62, 48205, 1298, 1160, 11, 366, 22510, 62,
        8344, 541, 2334, 1298, 642, 92, 198, 198, 48, 25, 14862, 468, 1315, 5054, 290, 513, 2460,
        13, 1002, 14862, 36319, 262, 5054, 21894, 1022, 262, 2460, 11, 703, 867, 857, 1123, 530,
        651, 30, 198, 40386, 25,
    ];

    let TOKEN_MAPPING: HashMap<u32, &str> = maplit::hashmap! {
        19779 => " {\"",
        6259 => "person",
        1298 => "\":",
        366 => " \"",
        44484 => "Alice",
        1600 => "\",",
        15252 => "object",
        18040 => "apple",
        8344 => "rec",
        48137 => "ipient",
        4871 => "class",
        9830 => "mate",
        22510 => "num",
        62 => "_",
        48205 => "objects",
        1160 => " 20",
        11 => ",",
        541 => "ip",
        2334 => "ients",
        642 => " 5",
        92 => "}",
    };

    let (output_tx, output) = tokio::sync::mpsc::unbounded_channel::<char>();
    tokio::spawn(async move {
        let mut gen_toks = Vec::<u32>::new();
        let mut gen_str = "".to_owned();
        loop {
            let mut cur_toks = PROMPT_TOKS.clone();
            cur_toks.append(&mut gen_toks.clone());
            let next_tok = do_sample(&cdm_endpoint, &cur_toks).await;
            let next_tok_str = TOKEN_MAPPING[&next_tok];

            for c in next_tok_str.chars() {
                output_tx.send(c).unwrap();
            }

            // let next_gen = cur_toks.clone();
            // next_gen.push(next_tok);
            gen_toks.push(next_tok);

            // let next_gen_str = gen_str.clone();
            // next_gen_str.push_str(next_tok_str);
            gen_str.push_str(next_tok_str);

            match serde_json::from_str::<serde_json::Value>(&gen_str) {
                Ok(_) => break,
                Err(_) => {}
            }
        }
    });

    output
}

pub async fn run(cdm_endpoint: String, times: &mut Vec<Instant>) -> Result<(), Box<dyn Error>> {
    let streams = (0..10)
        .into_iter()
        .map(|_| constrained_decode(cdm_endpoint.clone()));
    let mut stream = concat_strings(iter_to_channel(streams));

    let mut lock = stdout().lock();
    while let Some(c) = stream.recv().await {
        times.push(Instant::now());
        write!(lock, "{}", c).unwrap();
        stdout().flush().unwrap();
    }

    Ok(())
}
