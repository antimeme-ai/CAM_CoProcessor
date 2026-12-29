//! What can a tool do with three bits of advance information? Offline only.
mod bank;
mod goals;
mod physical;
use std::io;
use std::path::Path;
use std::process::ExitCode;

fn run(args: &[String]) -> io::Result<()> {
    match args {
        [cmd, dest] if cmd == "bands" => goals::write(Path::new(dest)),
        [cmd, name, dest] if cmd == "bank" => bank::write(name, Path::new(dest)),
        _ => Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "cam-advance bands DIRECTORY\ncam-advance bank NAME DIRECTORY\nNAME is development, sample, earlier, fit, tune, compare, lowered or uniform.\nUse a new directory. Offline simulator only.",
        )),
    }
}
fn main() -> ExitCode {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if let Err(e) = run(&args) {
        eprintln!("{e}");
        return ExitCode::FAILURE;
    }
    ExitCode::SUCCESS
}
