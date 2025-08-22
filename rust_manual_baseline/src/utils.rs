use tokio::sync::mpsc::UnboundedReceiver;

pub fn concat_strings(
    strings: UnboundedReceiver<UnboundedReceiver<char>>,
) -> UnboundedReceiver<char> {
    let (output_tx, output) = tokio::sync::mpsc::unbounded_channel::<char>();

    tokio::spawn(async move {
        let mut strings = strings;
        while let Some(mut excursion_queue) = strings.recv().await {
            while let Some(c) = excursion_queue.recv().await {
                output_tx.send(c).unwrap();
            }
        }
        drop(output_tx);
    });

    output
}

pub fn iter_to_channel<I, T>(inp: I) -> UnboundedReceiver<T>
where
    I: Iterator<Item = T>,
{
    let (output_tx, output) = tokio::sync::mpsc::unbounded_channel::<T>();
    for t in inp {
        output_tx.send(t).unwrap();
    }
    drop(output_tx);
    output
}
