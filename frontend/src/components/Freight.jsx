import React from "react";
function Wheel({ x }) {
  return (
    <g transform={"translate(" + x + " 169)"}>
      <circle r="21" fill="#000000" stroke="#e5e5e5" strokeWidth="1.4" />
      <circle r="17" fill="none" stroke="#14213d" strokeWidth="5" />
      <circle r="11" fill="#14213d" stroke="#e5e5e5" />
      {Array.from({ length: 8 }, (_, i) => (
        <circle
          key={i}
          cx="8"
          cy="0"
          r="1.3"
          fill="#e5e5e5"
          transform={"rotate(" + 45 * i + ")"}
        />
      ))}
      <circle r="4" fill="#fca311" />
    </g>
  );
}
export default function Freight() {
  return (
    <svg className="freight" viewBox="0 0 650 233" aria-hidden="true">
      <defs>
        <linearGradient id="metal" x2=".15" y2="1">
          <stop stopColor="#e5e5e5" stopOpacity=".23" />
          <stop offset=".09" stopColor="#14213d" />
          <stop offset="1" stopColor="#000000" />
        </linearGradient>
        <linearGradient id="cab" x2=".3" y2="1">
          <stop stopColor="#ffffff" />
          <stop offset=".28" stopColor="#fca311" />
          <stop offset="1" stopColor="#fca311" stopOpacity=".7" />
        </linearGradient>
        <pattern id="rib" width="10" height="116" patternUnits="userSpaceOnUse">
          <path d="M1 0V116" stroke="#ffffff" opacity=".16" />
          <path d="M4 0V116" stroke="#000000" strokeWidth="2" opacity=".48" />
        </pattern>
        <pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse">
          <circle cx="2" cy="2" r=".9" fill="#e5e5e5" opacity=".28" />
        </pattern>
      </defs>
      <rect width="650" height="230" fill="url(#dots)" />
      <g stroke="#e5e5e5" opacity=".33" fill="none">
        <path d="M44 20H600M61 11V211M582 12V212M23 190H630M9 201H616" />
        <path d="M54 27l14-14M575 27l14-14M54 197l14-14M575 197l14-14" />
      </g>
      <g fill="none" stroke="#fca311">
        <path d="M5 68H131M10 122H95M32 135H88M30 80H78" opacity=".75" />
        <path
          className="signal"
          d="M7 201H609"
          strokeWidth="2"
          strokeDasharray="32 580"
        />
      </g>
      <path d="M84 149H527V164H84Z" fill="#000000" stroke="#e5e5e5" />
      <path
        d="M80 40H440V148H80Z"
        fill="url(#metal)"
        stroke="#e5e5e5"
        strokeWidth="1.4"
      />
      <path
        d="M86 46H433V141H86Z"
        fill="url(#rib)"
        stroke="#e5e5e5"
        strokeOpacity=".6"
      />
      <path
        d="M80 145H440"
        stroke="#fca311"
        strokeWidth="3"
        strokeDasharray="21 10"
      />
      <path
        d="M184 70H301L287 87H223L217 94H185L199 78H184ZM225 92H282L269 108H211ZM208 113H264L250 129H194Z"
        fill="#fca311"
        transform="translate(72 17) scale(.74)"
      />
      <path
        d="M453 143V56Q454 41 469 42Q520 45 537 85L556 124L561 134V168H541Q539 140 516 140Q492 140 488 168H443V143Z"
        fill="url(#cab)"
        stroke="#fca311"
        strokeWidth="1.8"
      />
      <path
        d="M458 59Q493 58 532 84H481V139H457ZM489 88H532L546 118H489Z"
        fill="url(#metal)"
        stroke="#000000"
        strokeWidth="2"
      />
      <path d="M495 92H529L539 113Z" fill="#ffffff" opacity=".22" />
      <path
        d="M484 86H533L550 120V141H540L529 136H485ZM490 125H503M455 146H481M455 153H481M455 160H481M543 126H561V104H555"
        fill="none"
        stroke="#000000"
        strokeWidth="2"
      />
      <rect x="549" y="143" width="11" height="8" fill="#ffffff" />
      <rect
        x="540"
        y="161"
        width="26"
        height="8"
        rx="2"
        fill="#14213d"
        stroke="#e5e5e5"
      />
      <path d="M561 143L645 127V171L561 151Z" fill="#fca311" opacity=".09" />
      <rect
        x="212"
        y="159"
        width="92"
        height="19"
        rx="3"
        fill="url(#metal)"
        stroke="#e5e5e5"
      />
      <path
        d="M226 160V177M291 160V177M320 163V181H336"
        fill="none"
        stroke="#e5e5e5"
        strokeWidth="2"
      />
      {[116, 161, 373, 418, 515].map((x) => (
        <Wheel x={x} key={x} />
      ))}
      <path
        d="M101 215H535"
        stroke="#e5e5e5"
        strokeOpacity=".4"
        strokeDasharray="1 6"
        strokeWidth="5"
      />
    </svg>
  );
}
