import { spawn } from 'child_process';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

console.log("=== PTERODACTYL WRAPPER START ===");
console.log("Starting Python cat finder script...");

// Attempt to run python -u main.py
const runPython = (cmd) => {
    const child = spawn(cmd, ['-u', path.join(__dirname, 'main.py')], { stdio: 'inherit' });
    
    child.on('error', (err) => {
        console.error(`Failed to start process using "${cmd}":`, err.message);
        if (cmd === 'python') {
            console.log('Retrying with "python3"...');
            runPython('python3');
        } else {
            console.error("Could not start Python. Please ensure Python is installed in the container.");
            process.exit(1);
        }
    });

    child.on('exit', (code) => {
        console.log(`Python process exited with code ${code}`);
        process.exit(code || 0);
    });
};

runPython('python');
