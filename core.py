from enum import Enum
import re
import shlex
import time
import subprocess
import shutil
import os
from typing import Union
from system import run_and_check, CommandValidationException

class BluezAddressType(Enum):
    BR_EDR = 0
    LE_PUBLIC = 1
    LE_RANDOM = 2

    def __str__(self):
        return self.name

def is_valid_bluezaddress(address: str) -> bool:
    try:
        Address(address)
        return True
    except ValueError:
        return False

class Address:
    regexp = re.compile(r"(?i:^([\da-f]{2}:){5}[\da-f]{2}$)")
    
    def __init__(self, value: str):
        if self.regexp.match(value) is None:
            raise ValueError(f"{value} is not a valid bluetooth address")
        self._address = value.lower()

    def __str__(self):
        return self._address

    def __eq__(self, other):
        return self._address == str(other).lower()

class BluezTarget:
    regexp = re.compile(r"(?i:^([\da-f]{2}:){5}[\da-f]{2}$)")
    
    def __init__(
        self, address: str, type: Union[int, BluezAddressType] = BluezAddressType.BR_EDR
    ):
        self.address = Address(address)
        if isinstance(type, int):
            type = BluezAddressType(type)
        elif isinstance(type, str):
            type = BluezAddressType(int(type))
        self.type = type

    def __eq__(self, other):
        return self.address == other.address and self.type == other.type

class BluezIoCaps(Enum):
    DisplayOnly = 0
    DisplayYesNo = 1
    KeyboardOnly = 2
    NoInputNoOutput = 3
    KeyboardDisplay = 4

def get_mic_source_name(target: BluezTarget, verbose: bool = False) -> str:
    """Busca dinamicamente o nome da source do microfone via pactl, com regex expandida para 2026."""
    addr = normalize_address(target)
    patterns = ['bluez_source', 'headset_head_unit', 'handsfree_head_unit', 'hfp_hf', 'sco', 'le_audio_unicast']
    
    try:
        out = subprocess.check_output("pactl list sources short", shell=True).decode()
        for line in out.splitlines():
            parts = line.split()
            if len(parts) > 1 and addr in parts[1] and any(p in parts[1] for p in patterns):
                if verbose:
                    print(f"Source encontrada: {parts[1]}")
                return parts[1]
    except Exception as e:
        raise ValueError(f"Erro ao buscar source para {addr}: {e}")
    
    raise ValueError(f"Source não encontrada para {addr}. Verifique pactl list sources manualmente.")

def normalize_address(target: BluezTarget) -> str:
    return str(target.address).upper().replace(":", "_")

def to_card_name(target: BluezTarget) -> str:
    return "bluez_card." + normalize_address(target=target)

def pair(target: BluezTarget, verbose: bool = False, retries: int = 3) -> bool:
    """Pairing com fallback de agentes e retries para BlueZ 5.85+ em 2026."""
    address = str(target.address)
    agents = ["NoInputNoOutput", "KeyboardOnly", "DisplayYesNo"]  # Fallback chain
    
    for attempt in range(1, retries + 1):
        for agent in agents:
            try:
                # Remover pairing anterior
                run_and_check(shlex.split(f"bluetoothctl remove {address}"), verbose=verbose)
                
                # Scan mais longo para detecção em 2026
                run_and_check(shlex.split("bluetoothctl scan on"), verbose=verbose)
                time.sleep(10)
                run_and_check(shlex.split("bluetoothctl scan off"), verbose=verbose)
                
                # Pair com agente atual
                pair_cmd = f"""echo -e 'power on\\nagent {agent}\\ndefault-agent\\npair {address}\\ntrust {address}\\nquit' | bluetoothctl"""
                out = run_and_check(pair_cmd, shell=True, verbose=verbose)
                
                if "Pairing successful" in out or "already exists" in out:
                    if verbose:
                        print(f"Pairing bem-sucedido na tentativa {attempt} com agente {agent}!")
                    return True
                else:
                    if verbose:
                        print(f"Falha no pairing com {agent} na tentativa {attempt}: {out}")
            except CommandValidationException as e:
                if verbose:
                    print(f"Erro no pairing (tentativa {attempt}, agente {agent}): {e}")
                if "Authentication Failed" not in str(e):
                    raise e
        
        if verbose:
            print(f"Retry {attempt} falhou. Tentando novamente...")
    
    return False

def connect(target: BluezTarget, timeout: int = 10, verbose: bool = False, retries: int = 3) -> bool:
    """Conexão com timeout maior, retries e check para LE em 2026."""
    address = str(target.address)
    for attempt in range(1, retries + 1):
        try:
            run_and_check(shlex.split(f"bluetoothctl --timeout {timeout} scan on"), verbose=verbose)
            time.sleep(5)  # Tempo extra para scan
            run_and_check(shlex.split("bluetoothctl scan off"), verbose=verbose)
            
            out = run_and_check(shlex.split(f"bluetoothctl connect {address}"), verbose=verbose)
            if "Connection successful" in out or "already connected" in out:
                if verbose:
                    print(f"Conexão bem-sucedida na tentativa {attempt}!")
                return True
            else:
                if verbose:
                    print(f"Falha na conexão tentativa {attempt}: {out}")
        except Exception as e:
            if verbose:
                print(f"Erro na conexão tentativa {attempt}: {e}")
    
    return False

def set_profile(card_name: str, verbose: bool = False) -> str:
    """Seta perfil com chain de fallbacks para PipeWire/BlueZ 2026."""
    profiles = ["headset-head-unit-msbc", "headset-head-unit", "handsfree-head-unit"]
    for profile in profiles:
        try:
            run_and_check(shlex.split(f"pactl set-card-profile {card_name} {profile}"), verbose=verbose)
            if verbose:
                print(f"Perfil setado: {profile}")
            return profile
        except Exception as e:
            if verbose:
                print(f"Falha ao setar {profile}: {e}")
    raise ValueError("Não foi possível setar nenhum perfil compatível.")

def record(target: BluezTarget, outfile: str, verbose: bool = True):
    card_name = to_card_name(target)
    set_profile(card_name, verbose=verbose)
    
    source_name = get_mic_source_name(target, verbose=verbose)
    
    # Detectar ferramenta (PipeWire 1.6+ priority)
    rec_cmd_path = shutil.which('pw-record') or shutil.which('parecord')
    if not rec_cmd_path:
        raise Exception("Instale pipewire-audio-client-libraries ou pulseaudio-utils.")
    
    rec_cmd = os.path.basename(rec_cmd_path)
    if rec_cmd == 'pw-record':
        cmd = [rec_cmd_path, '--target', source_name, '--rate=16000', outfile]  # Sample rate HFP padrão
    else:
        cmd = [rec_cmd_path, '-d', source_name, '--rate=16000', outfile]
    
    if verbose:
        print(f"Iniciando gravação com: {' '.join(cmd)}")
    
    try:
        run_and_check(cmd, is_valid=lambda _: True, verbose=verbose)
    except KeyboardInterrupt:
        if verbose:
            print("Gravação interrompida.")
    except Exception as e:
        if verbose:
            print(f"Erro na gravação: {e}")
        raise e

def playback(sink: str, file: str, verbose: bool = True):
    play_cmd_path = shutil.which('pw-play') or shutil.which('paplay')
    if not play_cmd_path:
        raise Exception("Instale pipewire-audio-client-libraries ou pulseaudio-utils.")
    
    play_cmd = os.path.basename(play_cmd_path)
    if play_cmd == 'pw-play':
        cmd = [play_cmd_path, '--target', sink, file]
    else:
        cmd = [play_cmd_path, '-d', sink, file]
    
    if verbose:
        print(f"Reproduzindo com: {' '.join(cmd)}")
    
    run_and_check(cmd, verbose=verbose)
