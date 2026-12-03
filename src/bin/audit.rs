// Compares the shipped Mejiro Engine v0.2.1 with the current HTML's expected text.
// IMPORTANT: include_commands=true is the actual command-enabled preview,
// whereas include_commands=false is the lower-priority procedural dictionary.
use mejiro_engine::{translate, Request, State};
use std::{env, fs::File, io::{BufRead, BufReader, BufWriter, Write}};

fn quote(s: &str) -> String {
    format!("\"{}\"", s.replace('"', "\"\""))
}

#[derive(Default)]
struct Counters {
    rows: u64,
    match_both: u64,
    match_runtime: u64,
    match_procedural: u64,
    mismatch: u64,
    runtime_control: u64,
    error: u64,
}
fn row(writer: &mut BufWriter<File>, cells: &[&str]) -> std::io::Result<()> {
    let quoted = cells.iter().map(|s| quote(s)).collect::<Vec<_>>().join(",");
    writeln!(writer, "{}", quoted)
}
fn main() -> std::io::Result<()> {
    let args: Vec<String> = env::args().collect();
    if args.len() != 3 {
        eprintln!("Usage: audit <input.tsv> <report.csv>");
        std::process::exit(2);
    }
    let input = File::open(&args[1])?;
    let mut report = BufWriter::new(File::create(&args[2])?);
    writeln!(report, "category,stroke,expected,actual_runtime,actual_procedural,previous_vowel,status,runtime_operations,procedural_operations,notes")?;
    let mut count = Counters::default();
    for (line_index, line) in BufReader::new(input).lines().enumerate() {
        let line = line?;
        if line_index == 0 { continue; }
        let cells: Vec<&str> = line.split('\t').collect();
        count.rows += 1;
        if cells.len() != 4 {
            count.error += 1;
            let note = format!("malformed TSV line {} ({} columns)", line_index + 1, cells.len());
            row(&mut report, &["", "", "", "", "", "", "INPUT_ERROR", "", "", &note])?;
            continue;
        }
        let (cat, stroke, expected, vowel) = (cells[0], cells[1], cells[2], cells[3]);
        let mut state = State::default();
        if !vowel.is_empty() {
            match state.with_vowel(vowel) {
                Ok(v) => state = v,
                Err(e) => {
                    count.error += 1;
                    let message = format!("with_vowel: {:?}", e);
                    row(&mut report, &[cat, stroke, expected, "", "", vowel, "STATE_ERROR", "", "", &message])?;
                    continue;
                }
            }
        }
        // Both variants use the SAME state. The first does not mutate it.
        let runtime = translate(stroke, state, true);
        let procedural = translate(stroke, state, false);
        let rtext = runtime.as_ref().map(|t| t.output.text.as_str()).unwrap_or("");
        let ptext = procedural.as_ref().map(|t| t.output.text.as_str()).unwrap_or("");
        let rops = runtime.as_ref().map(|t| t.output.operations().len()).unwrap_or(0);
        let pops = procedural.as_ref().map(|t| t.output.operations().len()).unwrap_or(0);
        let rcontrols = runtime.as_ref().map(|t| t.request != Request::Output || rops > 0).unwrap_or(false);
        let rmatch = runtime.is_ok() && rtext == expected;
        let pmatch = procedural.is_ok() && ptext == expected;
        let status = if runtime.is_err() && procedural.is_err() {
            count.error += 1; "BOTH_ERROR"
        } else if rcontrols {
            count.runtime_control += 1; "RUNTIME_KEY_OR_CONTROL"
        } else if rmatch && pmatch {
            count.match_both += 1; "MATCH_BOTH"
        } else if rmatch {
            count.match_runtime += 1; "MATCH_RUNTIME_ONLY"
        } else if pmatch {
            count.match_procedural += 1; "MATCH_PROCEDURAL_ONLY"
        } else {
            count.mismatch += 1; "MISMATCH"
        };
        let r_note = runtime.as_ref().err().map(|e| format!("runtime_err={:?}", e)).unwrap_or_default();
        let p_note = procedural.as_ref().err().map(|e| format!("procedural_err={:?}", e)).unwrap_or_default();
        let note = format!("{} {}; runtime_request={:?}; procedural_request={:?}",r_note,p_note,
            runtime.as_ref().map(|t|t.request), procedural.as_ref().map(|t|t.request));
        let rops_str=rops.to_string();
        let pops_str=pops.to_string();
        row(&mut report, &[cat, stroke, expected, rtext, ptext, vowel, status, &rops_str, &pops_str, &note])?;
    }
    report.flush()?;
    println!("ROWS={} MATCH_BOTH={} MATCH_RUNTIME_ONLY={} MATCH_PROCEDURAL_ONLY={} RUNTIME_KEY_OR_CONTROL={} MISMATCH={} ERRORS={} REPORT={}",
        count.rows,count.match_both,count.match_runtime,count.match_procedural,count.runtime_control,count.mismatch,count.error,args[2]);
    // Nonzero exit if actual findings require investigation; CSV remains intact.
    if count.mismatch>0 || count.error>0 || count.match_procedural>0 { std::process::exit(1) }
    Ok(())
}
