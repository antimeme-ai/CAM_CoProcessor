//! What can a tool do with three bits of advance information? Offline only.
mod bank;
mod goals;
mod lab;
mod live;
mod physical;
mod student;
use std::io;
use std::path::Path;
use std::process::ExitCode;

fn run(args: &[String]) -> io::Result<()> {
    match args {
        [cmd] if cmd == "lab" => lab::run(),
        [cmd, dest] if cmd == "bands" => goals::write(Path::new(dest)),
        #[cfg(not(target_os = "wasi"))]
        [cmd, dest] if cmd == "drawn" => bank::drawn(Path::new(dest)),
        [cmd, name, dest] if cmd == "bank" => bank::write(name, Path::new(dest)),
        [cmd, model] if cmd == "infer" => live::infer(Path::new(model)),
        [cmd, model] if cmd == "plans" => live::plans(Path::new(model)),
        [cmd, model, a, b, body] if cmd == "live" || cmd == "demo" => {
            live::pair(Path::new(model), a, b, body, cmd == "demo")
        }
        _ => Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "cam-advance lab < request.bin\ncam-advance bands DIRECTORY\ncam-advance infer MODEL < bands.bin\ncam-advance plans MODEL < first-goal-ids.txt\ncam-advance live MODEL A B BODY\ncam-advance demo MODEL A B BODY\ncam-advance bank NAME DIRECTORY\nNAME is development, sample, earlier, fit, tune, compare, lowered or uniform.\nUse a new directory. Offline simulator only.",
        )),
    }
}
fn main() -> ExitCode {
    let status = if cfg!(target_os = "wasi") {
        lab::run()
    } else {
        run(&std::env::args().skip(1).collect::<Vec<_>>())
    };
    if let Err(e) = status {
        eprintln!("{e}");
        return ExitCode::FAILURE;
    }
    ExitCode::SUCCESS
}
