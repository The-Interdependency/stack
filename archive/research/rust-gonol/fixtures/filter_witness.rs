// The qualification driver sends counted UTF-8 strings and ordered cases.
// Each count is an unsigned big-endian 32-bit integer.
use std::collections::BTreeMap;
use std::io::{self, Read, Write};

struct Case {
    id: String,
    observed: String,
    predictions: BTreeMap<String, String>,
}

include!("filters.rs");

fn take<'a>(stream: &mut &'a [u8], size: usize) -> io::Result<&'a [u8]> {
    let (item, rest) = stream.split_at_checked(size)
        .ok_or_else(|| io::Error::from(io::ErrorKind::UnexpectedEof))?;
    *stream = rest;
    Ok(item)
}

fn count(stream: &mut &[u8]) -> io::Result<usize> {
    Ok(u32::from_be_bytes(take(stream, 4)?.try_into().unwrap()) as usize)
}

fn label(stream: &mut &[u8]) -> io::Result<String> {
    let size = count(stream)?;
    String::from_utf8(take(stream, size)?.to_vec())
        .map_err(|err| io::Error::new(io::ErrorKind::InvalidData, err))
}

fn cases(stream: &mut &[u8], names: &[String]) -> io::Result<Vec<Case>> {
    (0..count(stream)?).map(|_| {
        let id = label(stream)?;
        let observed = label(stream)?;
        let predictions = names.iter().map(|name| Ok((name.clone(), label(stream)?)))
            .collect::<io::Result<_>>()?;
        Ok(Case { id, observed, predictions })
    }).collect()
}

fn write_count(writer: &mut impl Write, value: usize) -> io::Result<()> {
    let size = u32::try_from(value)
        .map_err(|err| io::Error::new(io::ErrorKind::InvalidData, err))?;
    writer.write_all(&size.to_be_bytes())
}

fn write_label(writer: &mut impl Write, value: &str) -> io::Result<()> {
    write_count(writer, value.len())?;
    writer.write_all(value.as_bytes())
}

fn main() -> io::Result<()> {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data)?;
    let mut stream = data.as_slice();
    let mut writer = io::BufWriter::new(io::stdout().lock());
    while !stream.is_empty() {
        let names = (0..count(&mut stream)?)
            .map(|_| label(&mut stream)).collect::<io::Result<Vec<_>>>()?;
        let discovery = cases(&mut stream, &names)?;
        let validation = cases(&mut stream, &names)?;
        let candidates = survivors(&names, &discovery);
        let remaining = survivors(&candidates, &validation);
        for group in [&candidates, &remaining] {
            write_count(&mut writer, group.len())?;
            for name in group { write_label(&mut writer, name)?; }
        }
        let counterexamples = failures(&candidates, &validation);
        write_count(&mut writer, counterexamples.len())?;
        for (case_id, hypothesis, predicted, observed) in counterexamples {
            for field in [case_id, hypothesis, predicted, observed] {
                write_label(&mut writer, &field)?;
            }
        }
    }
    writer.flush()
}
