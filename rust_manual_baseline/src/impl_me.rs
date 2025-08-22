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

fn get_ds_prompt(continent: &str) -> String {
    "What are 10 cities that are popular tourist destinations in ".to_owned() + continent + "? Please give a list of the form \"CITY, COUNTRY (EXPLANATION)\", with no bullets, on separate lines, with no blank lines."
}
fn get_ft_prompt(dest: &str) -> String {
    "What are ten fun things I can do on vacation in ".to_owned() + dest + "?"
}

pub async fn run(openai_endpoint: String, times: &mut Vec<Instant>) -> Result<(), Box<dyn Error>> {
    let mut cities_raw_stream =
        crate::openai::gpt(&openai_endpoint, &get_ds_prompt("Oceania")).await?;

    let (excursions_queuequeue_tx, mut excursions_queuequeue) =
        tokio::sync::mpsc::unbounded_channel::<UnboundedReceiver<char>>();

    let handle = tokio::spawn(async move {
        let cur: RefCell<String> = RefCell::new("".to_owned());
        while let Some(result) = cities_raw_stream.next().await {
            let response = result.unwrap();
            response.choices.iter().for_each(|chat_choice| {
                if let Some(ref content) = chat_choice.delta.content {
                    for c in content.chars() {
                        if c != '\n' {
                            cur.borrow_mut().push(c);
                        } else {
                            let city = cur.replace("".to_owned());
                            excursions_queuequeue_tx
                                .send(crate::openai::gpt_simple_stream(
                                    openai_endpoint.clone(),
                                    get_ft_prompt(&city),
                                ))
                                .unwrap();
                        }
                    }
                }
            });
        }
        excursions_queuequeue_tx
            .send(crate::openai::gpt_simple_stream(
                openai_endpoint,
                get_ft_prompt(&cur.take()),
            ))
            .unwrap();
        drop(excursions_queuequeue_tx);
    });

    let mut lock = stdout().lock();
    while let Some(mut excursion_queue) = excursions_queuequeue.recv().await {
        while let Some(c) = excursion_queue.recv().await {
            times.push(Instant::now());
            write!(lock, "{}", c).unwrap();
            stdout().flush().unwrap();
        }
    }

    handle.await?;
    Ok(())
}
