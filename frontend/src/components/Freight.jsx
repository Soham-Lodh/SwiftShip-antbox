import React from "react";

export default function Freight() {
  return (
    <svg
      className="freight"
      viewBox="0 0 720 300"
      role="img"
      aria-label="SwiftShip truck travelling on a road"
    >
      <defs>
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor="#07160A" />
          <stop offset="1" stopColor="#030804" />
        </linearGradient>
        <linearGradient id="road" x2="0" y2="1">
          <stop stopColor="#241038" />
          <stop offset="1" stopColor="#09040d" />
        </linearGradient>
        <linearGradient id="cargo" x2="0" y2="1">
          <stop stopColor="#99CFA4" />
          <stop offset="1" stopColor="#4b2865" />
        </linearGradient>
        <linearGradient id="cab" x2="0" y2="1">
          <stop stopColor="#F24D5C" />
          <stop offset="1" stopColor="#079c2a" />
        </linearGradient>
        <filter id="glow">
          <feGaussianBlur stdDeviation="5" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>
      <rect width="720" height="300" rx="24" fill="url(#sky)" />
      <circle cx="585" cy="74" r="34" fill="#F24D5C" opacity=".12" />
      <path d="M0 176Q150 132 286 174T720 151V220H0Z" fill="#120721" />
      <path d="M0 194Q120 158 252 192T720 171V224H0Z" fill="#26133d" />
      <g fill="#F24D5C" opacity=".34">
        <path d="M74 172l13-39 13 39zM111 174l18-53 18 53zM646 173l13-44 13 44z" />
      </g>
      <path d="M0 222L720 206V300H0Z" fill="url(#road)" />
      <g
        className="road-mark"
        stroke="#F24D5C"
        strokeWidth="4"
        strokeLinecap="round"
        opacity=".72"
      >
        <path d="M42 264h74M178 258h86M330 252h92M494 246h110M662 240h54" />
      </g>
      <g className="truck-body" transform="translate(148 35)">
        <path
          d="M50 101h312v94H50z"
          fill="url(#cargo)"
          stroke="#99CFA4"
          strokeWidth="2"
        />
        <path
          d="M62 113h288v70H62z"
          fill="none"
          stroke="#99CFA4"
          strokeOpacity=".3"
        />
        <path
          d="M72 114v70M94 114v70M116 114v70M138 114v70M160 114v70M182 114v70M204 114v70M226 114v70M248 114v70M270 114v70M292 114v70M314 114v70"
          stroke="#07160A"
          strokeOpacity=".25"
        />
        <path
          d="M362 147V95q0-18 18-18h47q22 0 33 18l25 43v57h-29q-2-27-28-27t-28 27h-38z"
          fill="url(#cab)"
          stroke="#F24D5C"
          strokeWidth="2"
        />
        <path
          d="M383 95h42l29 35h-71z"
          fill="#07160A"
          stroke="#99CFA4"
          strokeWidth="2"
        />
        <path d="M364 153h116" stroke="#030804" strokeWidth="5" />
        <path d="M58 179h292" stroke="#F24D5C" strokeWidth="3" />
        {[110, 325, 417].map((x) => (
          <g key={x} transform={`translate(${x} 202)`}>
            <circle r="25" fill="#030804" stroke="#99CFA4" strokeWidth="3" />
            <circle r="12" fill="#07160A" stroke="#F24D5C" strokeWidth="3" />
          </g>
        ))}
        <path
          d="M452 154h25"
          stroke="#F24D5C"
          strokeWidth="5"
          filter="url(#glow)"
        />
      </g>
      <text x="28" y="38" fill="#99CFA4" fontSize="11" letterSpacing="3">
        LIVE ROUTE / EASTBOUND
      </text>
      <circle cx="28" cy="55" r="4" fill="#F24D5C" filter="url(#glow)" />
      <text x="40" y="59" fill="#F24D5C" fontSize="12">
        IN TRANSIT
      </text>
    </svg>
  );
}
