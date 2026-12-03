// Official session/postfix regression cases. Unlike `translate`, this exercises
// Session history, erase-and-insert, and host acknowledgement semantics.
use mejiro_engine::{Event, EventKind, Session};
use std::{env, fs::File, io::{BufRead, BufReader, BufWriter, Write}};

fn quote(s: &str) -> String { format!("\"{}\"", s.replace('"', "\"\"")) }
fn record(w: &mut BufWriter<File>, cells: &[&str]) -> std::io::Result<()> {
    writeln!(w,"{}",cells.iter().map(|s|quote(s)).collect::<Vec<_>>().join(","))
}
fn apply(text: &mut String, event: Event) -> Result<(), String> {
    let n = event.erase_units as usize;
    if n > text.chars().count() { return Err(format!("erase_units={} exceeds text",n)); }
    for _ in 0..n { text.pop(); }
    if matches!(event.kind, EventKind::Emit | EventKind::UndoRewrite) {
        text.push_str(event.output.text.as_str());
    }
    Ok(())
}
fn execute(strokes: &str) -> Result<String,String> {
    let mut session: Session<20> = Session::new();
    session.set_postfix(true);
    let mut text = String::new();
    for stroke in strokes.split('/').map(str::trim) {
        if stroke.is_empty() { return Err("empty stroke".to_string()); }
        let event = session.process(stroke).map_err(|e|format!("process({}): {:?}",stroke,e))?;
        if let Some(ticket) = event.ticket.filter(|_| !event.output.is_empty()) {
            let units = event.inserted_units.map_or_else(
                || event.output.text.as_str().chars().count() as u32,
                u32::from,
            );
            session.acknowledge(ticket, units).map_err(|e|format!("acknowledge({}): {:?}",stroke,e))?;
        }
        apply(&mut text,event)?;
    }
    Ok(text)
}
fn main() -> std::io::Result<()> {
    let args:Vec<String>=env::args().collect();
    if args.len()!=3 {eprintln!("Usage: audit_session <postfix.tsv> <out.csv>"); std::process::exit(2);}
    let input=BufReader::new(File::open(&args[1])?);
    let mut out=BufWriter::new(File::create(&args[2])?);
    record(&mut out,&["stroke_sequence","expected","actual","status","error"])?;
    let mut total=0; let mut failed=0;
    for (idx,line) in input.lines().enumerate() {
        let line=line?;
        if idx==0 { continue; }
        let cells: Vec<&str>=line.split('\t').collect();
        total+=1;
        if cells.len()!=2 {
            failed+=1;
            record(&mut out,&["","","","INPUT_ERROR","wrong column count"])?;
            continue;
        }
        let (strokes,expected)=(cells[0],cells[1]);
        match execute(strokes) {
            Ok(actual) => {
                let status=if actual==expected {"MATCH"} else {failed+=1;"MISMATCH"};
                record(&mut out,&[strokes,expected,&actual,status,""])?;
            },
            Err(e) => {failed+=1;record(&mut out,&[strokes,expected,"","ERROR",&e])?;}
        }
    }
    out.flush()?;
    println!("SESSION_TOTAL={} SESSION_FAILED={}",total,failed);
    if failed>0 {std::process::exit(1)}
    Ok(())
}
