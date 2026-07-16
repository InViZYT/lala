import { execSync } from 'child_process';

console.log("=== DIAGNOSTIC START ===");
try {
    const nodeVersion = process.version;
    console.log("Node.js Version:", nodeVersion);
    
    const pythonVersion = execSync('python3 --version').toString().trim();
    console.log("Python3 is available:", pythonVersion);
} catch (e) {
    console.log("Python3 is NOT available directly. Error:", e.message);
    try {
        const pythonVersion2 = execSync('python --version').toString().trim();
        console.log("Python is available:", pythonVersion2);
    } catch (e2) {
        console.log("Python (standard) is NOT available either. Error:", e2.message);
    }
}
console.log("=== DIAGNOSTIC END ===");
process.exit(0);
