use core::f64;
use std::cell::RefCell;
use std::collections::BTreeMap;
use std::error::Error;
use std::io::{stdout, Write};
use std::thread;
use std::time::{Duration, Instant};

use async_openai::config::OpenAIConfig;
use async_openai::error::OpenAIError;
use async_openai::types::{
    ChatCompletionFunctionsArgs, ChatCompletionRequestMessage, ChatCompletionRequestSystemMessage,
    ChatCompletionRequestSystemMessageArgs, ChatCompletionRequestUserMessageArgs,
    ChatCompletionResponseStream, ChatCompletionToolArgs, ChatCompletionToolChoiceOption,
    ChatCompletionToolType, CreateChatCompletionResponse, FunctionObjectArgs,
};
use async_openai::{types::CreateChatCompletionRequestArgs, Client};
use futures::StreamExt;
use tokio::sync::mpsc::{self, UnboundedReceiver, UnboundedSender};

pub const SYSTEM_PROMPT : &str = "You are ChatGPT, a large language model trained by OpenAI, based on the GPT-3.5 architecture. Knowledge cutoff: 2021-09 Current date: 2024-10-01";
pub const MODEL_NAME: &str = "gpt-3.5-turbo";

pub fn new_openai(endpoint: &str) -> Client<OpenAIConfig> {
    let api_key = "dummy";
    let config = OpenAIConfig::new()
        .with_api_key(api_key)
        .with_api_base(endpoint);

    let client = Client::with_config(config);
    client
}

pub async fn gpt(
    endpoint: &str,
    prompt: &str,
) -> Result<ChatCompletionResponseStream, OpenAIError> {
    let request = CreateChatCompletionRequestArgs::default()
        .model(MODEL_NAME)
        .temperature(0.0)
        .messages([
            ChatCompletionRequestSystemMessageArgs::default()
                .content(SYSTEM_PROMPT)
                .build()?
                .into(),
            ChatCompletionRequestUserMessageArgs::default()
                .content(prompt)
                .build()?
                .into(),
        ])
        .build()?;

    Ok(new_openai(endpoint).chat().create_stream(request).await?)
}

pub fn gpt_simple_stream(endpoint: String, prompt: String) -> UnboundedReceiver<char> {
    let (queue_tx, queue) = tokio::sync::mpsc::unbounded_channel::<char>();

    tokio::spawn(async move {
        let endpoint = endpoint;
        let mut stream = crate::openai::gpt(&endpoint, &prompt).await.unwrap();
        while let Some(result) = stream.next().await {
            let response = result.unwrap();
            response.choices.iter().for_each(|chat_choice| {
                if let Some(ref content) = chat_choice.delta.content {
                    for c in content.chars() {
                        queue_tx.send(c).unwrap();
                    }
                }
            })
        }
        drop(queue_tx);
    });

    return queue;
}

pub async fn gpt_tu(
    endpoint: &str,
    conv: Vec<ChatCompletionRequestMessage>,
    func_name: String,
    func_descr: String,
    func_params: serde_json::Value,
) -> Result<ChatCompletionResponseStream, OpenAIError> {
    let request = CreateChatCompletionRequestArgs::default()
        .model(MODEL_NAME)
        .temperature(0.0)
        .messages(conv)
        .tools(vec![ChatCompletionToolArgs::default()
            .r#type(ChatCompletionToolType::Function)
            .function(
                FunctionObjectArgs::default()
                    .name(func_name)
                    .description(func_descr)
                    .parameters(func_params)
                    .build()?,
            )
            .build()?])
        .tool_choice(ChatCompletionToolChoiceOption::Auto)
        .build()?;
    // .functions([ChatCompletionFunctionsArgs::default()
    //     .name(func_name)
    //     .description(func_descr)
    //     .parameters(func_params)
    //     .build()?])
    // .build()?;

    // Ok(new_openai().chat().create(request).await?)
    Ok(new_openai(endpoint).chat().create_stream(request).await?)
}

pub fn gpt_tu_stream(
    endpoint: String,
    conv: Vec<ChatCompletionRequestMessage>,
    func_name: String,
    func_descr: String,
    func_params: serde_json::Value,
) -> (UnboundedReceiver<char>, UnboundedReceiver<String>) {
    let (output_resp_tx, output_resp) = tokio::sync::mpsc::unbounded_channel::<char>();
    let (output_tools_tx, output_tools) = tokio::sync::mpsc::unbounded_channel::<String>();

    tokio::spawn(async move {
        let endpoint = endpoint;
        let mut stream = crate::openai::gpt_tu(&endpoint, conv, func_name, func_descr, func_params)
            .await
            .unwrap();

        let mut tool_args = BTreeMap::<i32, String>::new();
        while let Some(result) = stream.next().await {
            let response = result.unwrap();
            assert!(response.choices.len() == 1);
            response.choices.iter().for_each(|chat_choice| {
                if let Some(ref content) = chat_choice.delta.content {
                    for c in content.chars() {
                        output_resp_tx.send(c).unwrap();
                    }
                }
                if let Some(ref tool_calls) = chat_choice.delta.tool_calls {
                    for tool_call in tool_calls {
                        let index = tool_call.index;
                        if let Some(ref function) = tool_call.function {
                            if let Some(ref arg_delta) = function.arguments {
                                if !tool_args.contains_key(&index) {}
                                tool_args
                                    .entry(index)
                                    .or_insert(String::new())
                                    .push_str(arg_delta);
                            }
                        }
                    }
                }
            })
        }
        for tool_arg in tool_args.into_values() {
            eprintln!("Got tool arg");
            output_tools_tx.send(tool_arg).unwrap();
        }
        drop(output_resp_tx);
        drop(output_tools_tx);
    });

    (output_resp, output_tools)
}
