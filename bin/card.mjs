#!/usr/bin/env node
const c = {
  reset: "\x1b[0m",
  bold: "\x1b[1m",
  dim: "\x1b[2m",
  cyan: "\x1b[36m",
  blue: "\x1b[34m",
  green: "\x1b[32m",
  gray: "\x1b[90m",
};

const width = 56;
const top = `${c.cyan}╭${"─".repeat(width)}╮${c.reset}`;
const bot = `${c.cyan}╰${"─".repeat(width)}╯${c.reset}`;

function pad(plain, styled) {
  const gap = Math.max(0, width - 4 - plain.length);
  return `${c.cyan}│${c.reset}  ${styled}${" ".repeat(gap)}  ${c.cyan}│${c.reset}`;
}

const rows = [
  ["", ""],
  ["Jerry Chen (@jh1nresh)", `${c.bold}Jerry Chen${c.reset} ${c.gray}(@jh1nresh)${c.reset}`],
  ["Founder Engineer · Savvy & JeezLabs", `${c.dim}Founder Engineer · Savvy & JeezLabs${c.reset}`],
  ["", ""],
  ["Product:  https://savvy.jeezlabs.io", `${c.cyan}Product:${c.reset}  ${c.blue}https://savvy.jeezlabs.io${c.reset}`],
  ["Studio:   https://www.jeezlabs.io", `${c.cyan}Studio:${c.reset}   ${c.blue}https://www.jeezlabs.io${c.reset}`],
  ["GitHub:   https://github.com/jh1nresh", `${c.cyan}GitHub:${c.reset}   ${c.blue}https://github.com/jh1nresh${c.reset}`],
  ["X:        https://x.com/JhiNResH", `${c.cyan}X:${c.reset}        ${c.blue}https://x.com/JhiNResH${c.reset}`],
  ["Email:    jhinresh@gmail.com", `${c.cyan}Email:${c.reset}    jhinresh@gmail.com`],
  ["", ""],
  ["Stack:    SwiftUI · TypeScript · Solidity · Rust", `${c.green}Stack:${c.reset}    SwiftUI · TypeScript · Solidity · Rust`],
  ["Rule:     Model output stays a proposal until", `${c.green}Rule:${c.reset}     Model output stays a proposal until`],
  ["          tests, logs, or evidence verifies it.", `          tests, logs, or evidence verifies it.`],
  ["", ""],
];

console.log("\n" + [top, ...rows.map(([p, s]) => pad(p, s)), bot].join("\n") + "\n");
