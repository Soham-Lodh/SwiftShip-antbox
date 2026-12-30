import React, { useState } from "react";
import { Pause, Play } from "lucide-react";
export default function Freight({ loading = false }) {
  const [paused, set] = useState(false);
  return (
    <div className={"drive" + (paused ? " paused" : "")}>
      <div className="scenery" />
      <div className="rail" />
      <div className="tarmac" />
      <div className="rig">
        <img
          src="/hauler.webp"
          alt="SwiftShip truck travelling through the mountains"
          width="1440"
          height="510"
        />
        {/* Axle centres in the orthographic render, as percentages. */}
        {[
          [8.9, 75.8],
          [15.8, 76.8],
          [22.5, 77.8],
          [58.9, 82.8],
          [65.7, 83.6],
          [81.8, 85.5],
        ].map(([x, y]) => (
          <span
            aria-hidden
            key={x}
            className="hub"
            style={{ left: x + "%", top: y + "%" }}
          />
        ))}
        <div className="lights" />
      </div>
      <div className="rain" />
      {!loading && (
        <button
          type="button"
          className="motion-toggle"
          aria-label={paused ? "Play truck" : "Pause truck"}
          onClick={() => set(!paused)}
        >
          {paused ? <Play size={14} /> : <Pause size={14} />}
        </button>
      )}
    </div>
  );
}
