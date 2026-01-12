# utils/shell.py
"""
Shell command execution utilities for OWAIS-ROOT Framework
"""
import subprocess
import shlex
import threading
import queue
import time
from typing import Dict, List, Any, Optional, Callable, Tuple
from dataclasses import dataclass

@dataclass
class CommandResult:
    """Result of command execution"""
    returncode: int
    stdout: str
    stderr: str
    success: bool
    command: str
    execution_time: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'returncode': self.returncode,
            'stdout': self.stdout,
            'stderr': self.stderr,
            'success': self.success,
            'command': self.command,
            'execution_time': self.execution_time
        }

def run_command(command: str, timeout: Optional[float] = None, 
                shell: bool = False, cwd: Optional[str] = None,
                env: Optional[Dict] = None) -> CommandResult:
    """
    Run shell command
    
    Args:
        command: Command to execute
        timeout: Command timeout in seconds
        shell: Use shell execution
        cwd: Working directory
        env: Environment variables
        
    Returns:
        CommandResult object
    """
    start_time = time.time()
    
    try:
        if shell:
            process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=cwd,
                env=env
            )
        else:
            args = shlex.split(command)
            process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=cwd,
                env=env
            )
            
        try:
            stdout, stderr = process.communicate(timeout=timeout)
            returncode = process.returncode
            
            result = CommandResult(
                returncode=returncode,
                stdout=stdout.strip() if stdout else '',
                stderr=stderr.strip() if stderr else '',
                success=returncode == 0,
                command=command,
                execution_time=time.time() - start_time
            )
            
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, stderr = process.communicate()
            
            result = CommandResult(
                returncode=-1,
                stdout=stdout.strip() if stdout else '',
                stderr=f"Command timed out after {timeout} seconds",
                success=False,
                command=command,
                execution_time=time.time() - start_time
            )
            
    except Exception as e:
        result = CommandResult(
            returncode=-1,
            stdout='',
            stderr=str(e),
            success=False,
            command=command,
            execution_time=time.time() - start_time
        )
        
    return result

class AsyncCommandRunner:
    """Asynchronous command runner with real-time output"""
    
    def __init__(self):
        self.running_commands = {}
        self.output_queues = {}
        
    def run_async(self, command: str, command_id: str = None,
                  shell: bool = False, cwd: Optional[str] = None,
                  env: Optional[Dict] = None,
                  output_callback: Optional[Callable] = None) -> str:
        """
        Run command asynchronously
        
        Args:
            command: Command to execute
            command_id: Unique command ID
            shell: Use shell execution
            cwd: Working directory
            env: Environment variables
            output_callback: Callback for real-time output
            
        Returns:
            Command ID
        """
        if command_id is None:
            command_id = f"cmd_{int(time.time())}_{hash(command) % 10000}"
            
        output_queue = queue.Queue()
        self.output_queues[command_id] = output_queue
        
        def run():
            try:
                if shell:
                    process = subprocess.Popen(
                        command,
                        shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        bufsize=1,
                        universal_newlines=True,
                        cwd=cwd,
                        env=env
                    )
                else:
                    args = shlex.split(command)
                    process = subprocess.Popen(
                        args,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        bufsize=1,
                        universal_newlines=True,
                        cwd=cwd,
                        env=env
                    )
                    
                self.running_commands[command_id] = process
                
                # Read output in real-time
                for line in iter(process.stdout.readline, ''):
                    if output_callback:
                        output_callback(command_id, 'output', line.strip())
                    output_queue.put(('output', line.strip()))
                    
                process.wait()
                
                result = CommandResult(
                    returncode=process.returncode,
                    stdout='',  # Already captured line by line
                    stderr='',
                    success=process.returncode == 0,
                    command=command,
                    execution_time=0  # Not tracked in async mode
                )
                
                if output_callback:
                    output_callback(command_id, 'complete', result.to_dict())
                output_queue.put(('complete', result.to_dict()))
                
            except Exception as e:
                error_result = CommandResult(
                    returncode=-1,
                    stdout='',
                    stderr=str(e),
                    success=False,
                    command=command,
                    execution_time=0
                )
                
                if output_callback:
                    output_callback(command_id, 'error', error_result.to_dict())
                output_queue.put(('error', error_result.to_dict()))
                
            finally:
                self.running_commands.pop(command_id, None)
                self.output_queues.pop(command_id, None)
                
        # Start thread
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        
        return command_id
        
    def stop_command(self, command_id: str) -> bool:
        """
        Stop running command
        
        Args:
            command_id: Command ID
            
        Returns:
            True if command was stopped
        """
        if command_id in self.running_commands:
            process = self.running_commands[command_id]
            try:
                process.terminate()
                process.wait(timeout=5)
                return True
            except:
                try:
                    process.kill()
                    return True
                except:
                    pass
        return False
        
    def get_output(self, command_id: str, timeout: Optional[float] = None) -> List[Tuple[str, Any]]:
        """
        Get command output
        
        Args:
            command_id: Command ID
            timeout: Timeout for getting output
            
        Returns:
            List of output messages
        """
        if command_id not in self.output_queues:
            return []
            
        output_queue = self.output_queues[command_id]
        outputs = []
        
        try:
            while True:
                try:
                    msg_type, data = output_queue.get(timeout=timeout or 0.1)
                    outputs.append((msg_type, data))
                    if msg_type in ['complete', 'error']:
                        break
                except queue.Empty:
                    break
        except:
            pass
            
        return outputs
        
    def is_running(self, command_id: str) -> bool:
        """
        Check if command is running
        
        Args:
            command_id: Command ID
            
        Returns:
            True if command is running
        """
        return command_id in self.running_commands

def check_tool_available(tool_name: str) -> Tuple[bool, str]:
    """
    Check if tool is available
    
    Args:
        tool_name: Tool name
        
    Returns:
        Tuple of (is_available, path)
    """
    # Check common paths
    common_paths = [
        f"/usr/bin/{tool_name}",
        f"/usr/sbin/{tool_name}",
        f"/usr/local/bin/{tool_name}",
        f"/bin/{tool_name}",
        f"/sbin/{tool_name}",
        f"/opt/homebrew/bin/{tool_name}",
    ]
    
    # First check which
    result = run_command(f"which {tool_name}", timeout=5)
    if result.success:
        return True, result.stdout.strip()
        
    # Check specific paths
    for path in common_paths:
        if os.path.exists(path) and os.access(path, os.X_OK):
            return True, path
            
    return False, ''

def execute_with_sudo(command: str, password: Optional[str] = None) -> CommandResult:
    """
    Execute command with sudo
    
    Args:
        command: Command to execute
        password: Sudo password (optional, will prompt if not provided)
        
    Returns:
        CommandResult object
    """
    sudo_command = f"sudo {command}"
    
    if password:
        # Use expect or similar for password input
        # This is a simplified version
        full_command = f'echo "{password}" | sudo -S {command}'
        return run_command(full_command, shell=True)
    else:
        return run_command(sudo_command, shell=True)

def check_root_privileges() -> bool:
    """
    Check if running with root privileges
    
    Returns:
        True if running as root
    """
    return os.geteuid() == 0