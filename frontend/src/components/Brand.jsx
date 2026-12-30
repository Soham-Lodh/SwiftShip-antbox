import React from "react";
import { ArrowUpRight } from "lucide-react";
export function Brand() {
  return (
    <a className="brand" href="/" aria-label="SwiftShip home">
      <Mark />
      SwiftShip
    </a>
  );
}
export function Footer() {
  return (
    <footer className="endbar">
      <div className="frame">
        <Brand />
        <a href="/#process">How it works</a>
        <a href="/#faq">FAQ</a>
        <a href="/scan/">
          Start scan <ArrowUpRight size={16} />
        </a>
      </div>
    </footer>
  );
}

export function Mark() {
  return (
    <svg
      width="38"
      height="32"
      viewBox="0 0 40 32"
      fill="#f24d5c"
      aria-hidden="true"
    >
      <path d="M4 3H40L34 10H0ZM9 13H32L26 20H5ZM6 23H24L18 30H1Z" />
    </svg>
  );
}
