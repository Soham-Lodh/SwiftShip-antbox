import React from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { usd } from "../lib/api";
const colors = ["#F24D5C", "#99CFA4", "#07160A", "#99CFA4"];
export function Charts({ r, filter }) {
  const points = (rows) => rows.map((x) => ({ ...x, plot: Number(x.value) }));
  return (
    <div className="grid xl:grid-cols-[1.3fr_1fr] gap-4">
      <section>
        <h2>Exposure by carrier</h2>
        <small>Select a bar to filter · USD</small>
        <div className="h-60 mt-2">
          {r.carriers.length ? (
            <ResponsiveContainer>
              <BarChart
                layout="vertical"
                data={points(r.carriers).slice(0, 6)}
                margin={{ right: 15 }}
              >
                <CartesianGrid horizontal={false} strokeDasharray="3 5" />
                <XAxis
                  type="number"
                  tick={{ fontSize: 11 }}
                  tickFormatter={(v) => "$" + v}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={93}
                  tick={{ fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  cursor={{ fill: "#07160A" }}
                  contentStyle={{
                    background: "#030804",
                    borderColor: "#07160A",
                  }}
                  itemStyle={{ color: "#99CFA4" }}
                  formatter={(v) => [usd(v), "At risk"]}
                />
                <Bar
                  isAnimationActive={false}
                  dataKey="plot"
                  fill={colors[0]}
                  barSize={19}
                  radius={[0, 5, 5, 0]}
                  cursor="pointer"
                  onClick={(x) => filter("carrier", x.name)}
                />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            "No matching exceptions"
          )}
        </div>
        <details>
          <summary>All carriers</summary>
          {r.carriers.map((x) => (
            <button
              key={x.name}
              className="m-1"
              onClick={() => filter("carrier", x.name)}
            >
              {x.name} · {usd(x.value)}
            </button>
          ))}
        </details>
      </section>
      <section>
        <h2>Risk composition</h2>
        <small>By exception type · select a segment</small>
        <div className="relative h-44">
          <ResponsiveContainer>
            <PieChart>
              <Pie
                isAnimationActive={false}
                stroke="#030804"
                data={points(r.types)}
                dataKey="plot"
                innerRadius={59}
                outerRadius={80}
                paddingAngle={2}
                cursor="pointer"
                onClick={(x) => filter("kind", x.name)}
              >
                {r.types.map((x, i) => (
                  <Cell key={x.name} fill={colors[i]} />
                ))}
              </Pie>
              <Tooltip
                cursor={{ fill: "#07160A" }}
                contentStyle={{ background: "#030804", borderColor: "#07160A" }}
                itemStyle={{ color: "#99CFA4" }}
                formatter={usd}
              />
            </PieChart>
          </ResponsiveContainer>
          <div className="absolute top-1/2 left-1/2 -translate-1/2 text-center pointer-events-none">
            <b className="text-xl">{r.unpriced}</b>
            <small>unpriced</small>
          </div>
        </div>
        {r.types.map((x, i) => (
          <button
            key={x.name}
            onClick={() => filter("kind", x.name)}
            className="flex w-full items-center border-0 p-1 text-xs gap-2"
          >
            <span
              className="w-2 h-2 rounded-full"
              style={{ background: colors[i] }}
            />
            {x.name} ({x.count})<b className="ml-auto">{usd(x.value)}</b>
          </button>
        ))}
      </section>
    </div>
  );
}
