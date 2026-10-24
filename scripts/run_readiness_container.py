"""Run the baked image with runtime environment only, no mounts or CLI bridge."""
import argparse
import json
import os
import subprocess
import socket
from pathlib import Path
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--port', type=int, default=8087)
    parser.add_argument('--live-mode', choices=['live', 'frozen', 'off'])
    args = parser.parse_args()
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', args.port))
    config = dotenv_values(ROOT / '.env')
    runtime = dict(os.environ)
    command = ['docker', 'run', '-d', '--name', args.name, '--memory', '3g', '--cpus', '2',
        '-p', f'127.0.0.1:{args.port}:8080', '-e', 'RISK_LIVE_CHECK=off']
    if args.live_mode:
        command.extend(['-e', 'LIVE_MODE=' + args.live_mode])
    for name in ('NEBIUS_API_KEY', 'NVIDIA_API_KEY', 'TAVILY_API_KEY'):
        runtime[name] = os.getenv(name) or config.get(name) or ''
        command.extend(['-e', name])
    identity = subprocess.check_output([*command, args.image], env=runtime, text=True).strip()
    print(json.dumps({'container': identity, 'url': f'http://127.0.0.1:{args.port}', 'mounts': [], 'image': args.image}))
