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

const BASE_PROMPT : &str = "You are playing a game where, given 4 numbers, the goal is to combine them via arithmetic operations to reach 24. ";
const BEAM_SIZE: usize = 5;

pub fn gpt_propose(openai_endpoint: String, state: String) -> UnboundedReceiver<String> {
    let (queue_tx, queue) = tokio::sync::mpsc::unbounded_channel::<String>();

    tokio::spawn(async move {
        let request = CreateChatCompletionRequestArgs::default()
            .model(crate::openai::MODEL_NAME)
            .temperature(0.0)
            .messages([
                ChatCompletionRequestSystemMessageArgs::default()
                    .content(format!("{}Each time the user gives a list of numbers, propose different actions that could be taken two combine two of them. With each proposed action, also give the numbers remaining afterward.", BASE_PROMPT))
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content("2 8 8 14")
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(r#"2 + 8 = 10 | 8 10 14
8 / 2 = 4 | 4 8 14
14 + 2 = 16 | 8 8 16
2 * 8 = 16 | 8 14 16
8 - 2 = 6 | 6 8 14
14 - 8 = 6 | 2 6 8
14 /  2 = 7 | 7 8 8
14 - 2 = 12 | 8 8 12"#)
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content("3 7")
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(r#"4 + 8 = 12 | 12
8 / 4 = 2 | 2
8 - 4 = 4 | 4
8 + 4 = 12 | 12
8 * 4 = 24 | 24
4 - 8 = -4 | -4
4 / 8 = 0.5 | 0.5
4 * 8 = 24 | 24"#)
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content(state)
                    .build().unwrap()
                    .into(),
            ])
            .build().unwrap();

        let mut stream = crate::openai::new_openai(&openai_endpoint)
            .chat()
            .create_stream(request)
            .await
            .unwrap();

        let cur: RefCell<String> = RefCell::new("".to_owned());
        while let Some(result) = stream.next().await {
            let response = result.unwrap();
            response.choices.iter().for_each(|chat_choice| {
                if let Some(ref content) = chat_choice.delta.content {
                    for c in content.chars() {
                        if c != '\n' {
                            cur.borrow_mut().push(c);
                        } else {
                            let city = cur.replace("".to_owned());
                            split_propose_output(city, &queue_tx);
                        }
                    }
                }
            })
        }
        split_propose_output(cur.take(), &queue_tx);
        drop(queue_tx);
    });

    return queue;
}

pub fn split_propose_output(cur: String, output: &UnboundedSender<String>) {
    let pieces: Vec<&str> = cur.split(" | ").collect();
    if pieces.len() == 2 {
        output.send(pieces[1].to_owned()).unwrap();
    }
}

pub async fn gpt_score(openai_endpoint: String, state: String) -> f32 {
    eprintln!("GPT SCORE {}", &state);
    let ret = tokio::spawn(async move {
        eprintln!("GPT SCORE ASYNC {}", &state);
        let request = CreateChatCompletionRequestArgs::default()
            .model(crate::openai::MODEL_NAME)
            .temperature(0.0)
            .messages([
                ChatCompletionRequestSystemMessageArgs::default()
                    .content(format!("{}Each time the user gives a list of numbers, evaluate whether given numbers can reach 24. End your response with sure/likely/impossible on a new line.", BASE_PROMPT))
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content("10 14")
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(r#"10 + 14 = 24
sure"#)
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content("11 12")
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(r#"11 + 12 = 23
12 - 11 = 1
11 * 12 = 132
11 / 12 = 0.91
impossible"#)
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content("4 4 10")
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(r#"4 + 4 + 10 = 8 + 10 = 18
4 * 10 - 4 = 40 - 4 = 36
(10 - 4) * 4 = 6 * 4 = 24
sure"#)
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content("4 9 11")
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(r#"9 + 11 + 4 = 20 + 4 = 24
sure"#)
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content("5 7 8")
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(r#"5 + 7 + 8 = 12 + 8 = 20
(8 - 5) * 7 = 3 * 7 = 21
I cannot obtain 24 now, but numbers are within a reasonable range
likely"#)
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content("5 6 6")
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(r#"5 + 6 + 6 = 17
(6 - 5) * 6 = 1 * 6 = 6
I cannot obtain 24 now, but numbers are within a reasonable range
likely"#)
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content("10 10 11")
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(r#"10 + 10 + 11 = 31
(11 - 10) * 10 = 10
10 10 10 are all too big
impossible"#)
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content("1 3 3")
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestAssistantMessageArgs::default()
                    .content(r#"1 * 3 * 3 = 9
(1 + 3) * 3 = 12
1 3 3 are all too small
impossible"#)
                    .build().unwrap()
                    .into(),
                ChatCompletionRequestUserMessageArgs::default()
                    .content(state.clone())
                    .build().unwrap()
                    .into(),
            ])
            .build().unwrap();

        let mut stream = crate::openai::new_openai(&openai_endpoint)
            .chat()
            .create_stream(request)
            .await.unwrap();

        let mut content = String::new();
        while let Some(result) = stream.next().await {
            let response = result.unwrap();
            response.choices.iter().for_each(|chat_choice| {
                if let Some(ref chunk_content) = chat_choice.delta.content {
                    content.push_str(chunk_content);
                }
            })
        }

        let lines = content.split("\n");

        let s = lines.last().unwrap().to_lowercase();

        eprintln!("GPT SCORE ASYNC DONE");
        let ret = match s.as_str() {
            "sure" => 20.0,
            "likely" => 1.0,
            "impossible" => 0.001,
            _ => -1.0,
        };
        eprintln!("GPT SCORE ASYNC DONE | {} | {} | {}", state, s, ret);
        ret
    }).await.unwrap();
    eprintln!("GPT SCORE DONE");
    ret
}

pub async fn run(openai_endpoint: String, times: &mut Vec<Instant>) -> Result<(), Box<dyn Error>> {
    let initial_state = "4 5 6 10";
    let n_steps = 4;

    let (output_tx, mut output) = tokio::sync::mpsc::unbounded_channel::<String>();
    tokio::spawn(async move {
        let mut frontier = vec![initial_state.to_owned()];
        for i in 0..n_steps {
            eprintln!("LOOP {}", i);
            let (candidates_tx, mut candidates) = tokio::sync::mpsc::unbounded_channel::<String>();
            for s in frontier.iter() {
                let openai_endpoint = openai_endpoint.clone();
                let s2 = (*s).to_owned();
                let candidates_tx = candidates_tx.clone();
                tokio::spawn(async move {
                    eprintln!("    EXPANDING {} {}", i, s2);
                    let mut stream = gpt_propose(openai_endpoint, s2);
                    while let Some(cand) = stream.recv().await {
                        candidates_tx.send(cand).unwrap();
                    }
                });
            }
            drop(candidates_tx);
            let (candidates_scored_tx, mut candidates_scored) =
                tokio::sync::mpsc::unbounded_channel::<(String, f32)>();

            while let Some(cand) = candidates.recv().await {
                let openai_endpoint = openai_endpoint.clone();
                let candidates_scored_tx = candidates_scored_tx.clone();
                tokio::spawn(async move {
                    eprintln!("SCORING {}", &cand);
                    let score = gpt_score(openai_endpoint, cand.clone()).await;
                    eprintln!("SCORING {} DONE", &cand);
                    candidates_scored_tx.send((cand, score)).unwrap();
                });
            }
            drop(candidates_scored_tx);

            let mut candidates_scored_vec = Vec::new();
            while let Some(cand_score) = candidates_scored.recv().await {
                eprintln!("COLLECTING {:?}", &cand_score);
                candidates_scored_vec.push(cand_score);
            }

            candidates_scored_vec.sort_by(|(str_a, score_a), (str_b, score_b)| {
                score_b.total_cmp(score_a).then(str_b.cmp(str_a))
            });
            frontier = candidates_scored_vec[0..BEAM_SIZE.min(candidates_scored_vec.len())]
                .iter()
                .map(|(cand, _)| cand.to_owned())
                .collect();
            for x in frontier.iter() {
                output_tx.send(x.to_owned()).unwrap();
            }
        }
    });

    let mut lock = stdout().lock();
    while let Some(c) = output.recv().await {
        times.push(Instant::now());
        writeln!(lock, "{}", c).unwrap();
        stdout().flush().unwrap();
    }

    Ok(())
}
