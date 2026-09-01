"""
run_dataset_safe.py — Roda collect-dataset e para no primeiro VT 429.

Monitora o log do worker em paralelo. Quando detecta QuotaExceededError,
encerra o processo de coleta imediatamente e reporta quantas URLs foram
processadas com VT disponível.

Uso:
  python lupa_pipeline/run_dataset_safe.py --input lupa_pipeline/sample_mal_br.csv
  python lupa_pipeline/run_dataset_safe.py --input lupa_pipeline/sample_mal_br.csv --worker-log /tmp/lupa-worker-clean.log
"""

import argparse
import os
import subprocess
import sys
import threading
import time

WORKER_LOG_DEFAULT = "/tmp/lupa-worker-clean.log"
POLL_INTERVAL = 3  # segundos entre checagens do log


def _tail_for_quota(log_path: str, stop_event: threading.Event, quota_event: threading.Event):
    """Thread que monitora o log do worker e sinaliza quando detecta 429."""
    last_size = 0
    while not stop_event.is_set():
        try:
            size = os.path.getsize(log_path)
            if size > last_size:
                with open(log_path, encoding="utf-8", errors="replace") as f:
                    f.seek(last_size)
                    new_content = f.read()
                last_size = size
                if "QuotaExceededError" in new_content or "VT API erro 429" in new_content:
                    print("\n\n⚠  VT 429 detectado — parando coleta para preservar quota.", flush=True)
                    quota_event.set()
                    return
        except FileNotFoundError:
            pass
        time.sleep(POLL_INTERVAL)


def main():
    parser = argparse.ArgumentParser(description="Roda dataset e para no VT 429")
    parser.add_argument("--input", required=True, help="CSV de entrada (ex: lupa_pipeline/sample_mal_br.csv)")
    parser.add_argument("--worker-log", default=WORKER_LOG_DEFAULT, help="Caminho do log do worker")
    parser.add_argument("--resume", action="store_true", help="Passa --resume para o collect-dataset")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Erro: arquivo não encontrado: {args.input}", file=sys.stderr)
        sys.exit(1)

    if not os.path.exists(args.worker_log):
        print(f"Aviso: log do worker não encontrado em {args.worker_log}", file=sys.stderr)
        print("  O monitoramento de 429 não funcionará.", file=sys.stderr)

    cmd = ["npm", "run", "dataset", "--workspace=backend", "--",
           "--input", os.path.abspath(args.input)]
    if args.resume:
        cmd.append("--resume")

    print("=" * 60)
    print(f"  run_dataset_safe")
    print(f"  Input:  {args.input}")
    print(f"  Worker log: {args.worker_log}")
    print("=" * 60)
    print()

    stop_event = threading.Event()
    quota_event = threading.Event()

    monitor = threading.Thread(
        target=_tail_for_quota,
        args=(args.worker_log, stop_event, quota_event),
        daemon=True,
    )
    monitor.start()

    cwd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    proc = subprocess.Popen(
        " ".join(cmd),
        cwd=cwd,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    def _print_output():
        for line in proc.stdout:
            print(line, end="", flush=True)

    output_thread = threading.Thread(target=_print_output, daemon=True)
    output_thread.start()

    try:
        while proc.poll() is None:
            if quota_event.is_set():
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                print("\nColeta interrompida por VT quota. Dataset parcial salvo em dataset/.")
                print("Retome após o reset do VT (21h BRT) com --resume.")
                stop_event.set()
                return

            time.sleep(2)

    except KeyboardInterrupt:
        print("\nInterrompido pelo usuário.")
        proc.terminate()

    stop_event.set()
    rc = proc.wait()

    if rc == 0 and not quota_event.is_set():
        print("\nLote concluído com VT disponível durante toda a coleta.")
    elif rc != 0:
        print(f"\nProcesso encerrado com código {rc}.")


if __name__ == "__main__":
    main()
