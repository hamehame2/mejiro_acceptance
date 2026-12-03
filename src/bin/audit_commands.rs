use mejiro_engine::{translate, Request, State, Key};
use std::{env,fs::File,io::{BufRead,BufReader,BufWriter,Write}};
fn quote(s: &str)->String {format!("\"{}\"",s.replace('"',"\"\""))}
fn row(w:&mut BufWriter<File>,cells:&[&str])->std::io::Result<()> {
 writeln!(w,"{}",cells.iter().map(|x|quote(x)).collect::<Vec<_>>().join(","))
}
fn main()->std::io::Result<()> {
 let args:Vec<String>=env::args().collect();
 if args.len()!=3 {eprintln!("Usage: audit_commands <expected.tsv> <report.csv>");std::process::exit(2);}
 let input=BufReader::new(File::open(&args[1])?);
 let mut out=BufWriter::new(File::create(&args[2])?);
 row(&mut out,&["stroke","html_label","expected_text","actual_text","expected_request","actual_request","expected_keys","actual_keys","status","error"])?;
 let mut total=0;let mut fails=0;
 for (i,line) in input.lines().enumerate(){
  let line=line?; if i==0 {continue;}
  total+=1;
  let parts:Vec<&str>=line.split('\t').collect();
  if parts.len()!=6 { fails+=1;row(&mut out,&["","","","","","","","","INPUT_ERROR","wrong column count"])?;continue; }
  let (stroke,etext,erequest,k1,k2,label)=(parts[0],parts[1],parts[2],parts[3],parts[4],parts[5]);
  let keys=[k1,k2].iter().filter(|k| **k != "None").copied().collect::<Vec<_>>().join("|");
  match translate(stroke,State::default(),true){
   Ok(t)=>{
    let actual_keys=t.output.operations().iter().map(|x|format!("{:?}",x.key)).collect::<Vec<_>>().join("|");
    let req=format!("{:?}",t.request);
    let actual=t.output.text.as_str();
    let status=if actual==etext && req==erequest && actual_keys==keys {"MATCH"}else{fails+=1;"MISMATCH"};
    row(&mut out,&[stroke,label,etext,actual,erequest,&req,&keys,&actual_keys,status,""])?;
   }
   Err(e)=>{fails+=1;row(&mut out,&[stroke,label,etext,"",erequest,"",&keys,"","ERROR",&format!("{:?}",e)])?;}
  }
 }
 out.flush()?;
 println!("COMMAND_TOTAL={} COMMAND_FAILED={}",total,fails);
 if fails>0 {std::process::exit(1)}
 Ok(())
}
