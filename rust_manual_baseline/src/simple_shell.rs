use core::{f64, str};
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

pub fn simple_shell(cmd_str: &str, input: UnboundedReceiver<char>) -> UnboundedReceiver<char> {
    let (output_tx, output) = tokio::sync::mpsc::unbounded_channel::<char>();

    let mut cmd = Command::new(cmd_str);

    // Specifying that we want pipe both the output and the input.
    // Similarly to capturing the output, by configuring the pipe
    // to stdin it can now be used as an asynchronous writer.
    cmd.stdout(Stdio::piped());
    cmd.stdin(Stdio::piped());

    let mut child = cmd.spawn().expect("failed to spawn command");

    let mut stdin = child
        .stdin
        .take()
        .expect("child did not have a handle to stdin");
    let mut stdout = child
        .stdout
        .take()
        .expect("child did not have a handle to stdout");

    tokio::spawn(async move {
        let mut input = input;
        while let Some(c) = input.recv().await {
            let mut buffer = [0; 4];

            let s = c.encode_utf8(&mut buffer);
            stdin.write(s.as_bytes()).await.unwrap();
        }
        stdin.shutdown().await.unwrap();
        drop(stdin);

        let status = child
            .wait()
            .await
            .expect("child process encountered an error");

        // println!("child status was: {}", status);
    });

    tokio::spawn(async move {
        loop {
            match stdout.read_u8().await {
                Ok(b) => {
                    let bs = [b; 1];
                    let s = str::from_utf8(&bs).unwrap();
                    assert!(s.len() == 1);
                    output_tx.send(s.chars().nth(0).unwrap()).unwrap();
                }
                Err(e) => {
                    if e.kind() == ErrorKind::UnexpectedEof {
                        break;
                    } else {
                        panic!();
                    }
                }
            }
        }
        drop(output_tx);
    });

    output
}

async fn test_simple_shell() -> Result<(), Box<dyn Error>> {
    let (a_tx, a) = tokio::sync::mpsc::unbounded_channel::<char>();

    tokio::spawn(async move {
        loop {
            a_tx.send('a').unwrap();
            a_tx.send('b').unwrap();
            a_tx.send('c').unwrap();
            tokio::time::sleep(Duration::from_millis(1000)).await;
        }
        drop(a_tx);
    });

    let mut b = simple_shell("cat", a);

    while let Some(c) = b.recv().await {
        println!("GOT: {}", c);
    }

    Ok(())
}
