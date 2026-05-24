"use client";

import { useState, useMemo } from "react";
import { SCENARIOS, CATEGORIES, type Scenario } from "./scenarios";

const API_BASE = "http://localhost:8000";

interface AnalyzeResult {
  scenario: string;
  image: string;
  result: unknown;
  processing_time: number;
  image_base64: string;
}

function PointOverlay({
  points,
}: {
  points: Array<{ point: number[]; label: string }>;
}) {
  if (!Array.isArray(points)) return null;
  return (
    <svg
      className="absolute inset-0 w-full h-full"
      viewBox="0 0 1000 1000"
      preserveAspectRatio="none"
    >
      {points.map((p, i) => {
        if (!p.point || !Array.isArray(p.point)) return null;
        const [y, x] = p.point;
        return (
          <g key={i}>
            <circle
              cx={x}
              cy={y}
              r={8}
              fill="#2962FF"
              stroke="#fff"
              strokeWidth={2}
            />
            <text
              x={x + 12}
              y={y - 6}
              fill="#2962FF"
              fontSize={14}
              fontWeight="bold"
              stroke="#fff"
              strokeWidth={0.5}
              paintOrder="stroke"
            >
              {p.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function BboxOverlay({
  boxes,
}: {
  boxes: Array<{ box_2d: number[]; label: string }>;
}) {
  if (!Array.isArray(boxes)) return null;
  const colors = [
    "#FF0000",
    "#00FF00",
    "#0000FF",
    "#FFFF00",
    "#FF00FF",
    "#00FFFF",
    "#FFA500",
    "#800080",
    "#008080",
    "#FF6347",
  ];
  return (
    <svg
      className="absolute inset-0 w-full h-full"
      viewBox="0 0 1000 1000"
      preserveAspectRatio="none"
    >
      {boxes.map((b, i) => {
        if (!b.box_2d || !Array.isArray(b.box_2d)) return null;
        const [ymin, xmin, ymax, xmax] = b.box_2d;
        const color = colors[i % colors.length];
        return (
          <g key={i}>
            <rect
              x={xmin}
              y={ymin}
              width={xmax - xmin}
              height={ymax - ymin}
              fill="none"
              stroke={color}
              strokeWidth={3}
            />
            <text
              x={xmin + 4}
              y={ymin - 4}
              fill={color}
              fontSize={14}
              fontWeight="bold"
            >
              {b.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

function ResultDisplay({
  scenario,
  result,
}: {
  scenario: Scenario;
  result: AnalyzeResult;
}) {
  const data = result.result;

  const isPointData = (
    d: unknown
  ): d is Array<{ point: number[]; label: string }> =>
    Array.isArray(d) && d.length > 0 && d[0]?.point !== undefined;

  const isBboxData = (
    d: unknown
  ): d is Array<{ box_2d: number[]; label: string }> =>
    Array.isArray(d) && d.length > 0 && d[0]?.box_2d !== undefined;

  const hasTextResult = (
    d: unknown
  ): d is { text: string; generated_images?: string[] } =>
    typeof d === "object" &&
    d !== null &&
    "text" in d &&
    typeof (d as { text: string }).text === "string";

  return (
    <div className="space-y-4">
      {/* Annotated image with overlays */}
      <div className="relative inline-block">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={`data:image/png;base64,${result.image_base64}`}
          alt={scenario.name}
          className="max-w-full rounded-lg border border-gray-200"
          style={{ maxHeight: 500 }}
        />
        {isPointData(data) && <PointOverlay points={data} />}
        {isBboxData(data) && <BboxOverlay boxes={data} />}
      </div>

      {/* Generated images from code execution */}
      {hasTextResult(data) &&
        data.generated_images &&
        data.generated_images.length > 0 && (
          <div>
            <h4 className="text-sm font-semibold text-gray-600 mb-2">
              Generated Images
            </h4>
            <div className="flex gap-4 flex-wrap">
              {data.generated_images.map((imgB64, i) => (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  key={i}
                  src={`data:image/png;base64,${imgB64}`}
                  alt={`Generated ${i + 1}`}
                  className="max-w-md rounded-lg border border-gray-200"
                />
              ))}
            </div>
          </div>
        )}

      {/* Text response for code execution scenarios */}
      {hasTextResult(data) && (
        <div className="bg-gray-50 rounded-lg p-4 overflow-auto max-h-96">
          <h4 className="text-sm font-semibold text-gray-600 mb-2">
            Model Output
          </h4>
          <pre className="text-xs text-gray-800 whitespace-pre-wrap">
            {data.text}
          </pre>
        </div>
      )}

      {/* Raw JSON response */}
      <div className="bg-gray-50 rounded-lg p-4 overflow-auto max-h-96">
        <h4 className="text-sm font-semibold text-gray-600 mb-2">
          Raw Response
        </h4>
        <pre className="text-xs text-gray-800 whitespace-pre-wrap">
          {typeof data === "string" ? data : JSON.stringify(data, null, 2)}
        </pre>
      </div>
    </div>
  );
}

export default function Home() {
  const [selectedScenario, setSelectedScenario] = useState<string>(
    SCENARIOS[0].id
  );
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const scenario = useMemo(
    () => SCENARIOS.find((s) => s.id === selectedScenario)!,
    [selectedScenario]
  );

  const grouped = useMemo(() => {
    const groups: Record<string, Scenario[]> = {};
    for (const cat of CATEGORIES) {
      groups[cat] = SCENARIOS.filter((s) => s.category === cat);
    }
    return groups;
  }, []);

  const handleAnalyze = async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch(`${API_BASE}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scenario: selectedScenario }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || `HTTP ${res.status}`);
      }
      const data: AnalyzeResult = await res.json();
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-white">
      <header className="border-b border-gray-200 bg-gray-50 px-6 py-4">
        <h1 className="text-2xl font-bold text-gray-900">
          Gemini Robotics-ER Explorer
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Select a scenario and run analysis with the Gemini Robotics-ER model
        </p>
      </header>

      <div className="flex">
        {/* Sidebar - Scenario Selection via Radio Buttons */}
        <aside
          className="w-96 border-r border-gray-200 p-4 overflow-y-auto"
          style={{ maxHeight: "calc(100vh - 80px)" }}
        >
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-4">
            Scenarios
          </h2>

          {CATEGORIES.map((category) => (
            <div key={category} className="mb-4">
              <h3 className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2">
                {category}
              </h3>
              <div className="space-y-1">
                {grouped[category].map((s) => (
                  <label
                    key={s.id}
                    className={`flex items-start gap-3 p-2 rounded-lg cursor-pointer transition-colors ${
                      selectedScenario === s.id
                        ? "bg-blue-50 border border-blue-200"
                        : "hover:bg-gray-50 border border-transparent"
                    }`}
                  >
                    <input
                      type="radio"
                      name="scenario"
                      value={s.id}
                      checked={selectedScenario === s.id}
                      onChange={() => {
                        setSelectedScenario(s.id);
                        setResult(null);
                        setError(null);
                      }}
                      className="mt-1 accent-blue-600"
                    />
                    <div className="min-w-0">
                      <div className="text-sm font-medium text-gray-900">
                        {s.name}
                      </div>
                      <div className="text-xs text-gray-500 mt-0.5">
                        {s.description}
                      </div>
                    </div>
                  </label>
                ))}
              </div>
            </div>
          ))}
        </aside>

        {/* Main Content */}
        <main
          className="flex-1 p-6 overflow-y-auto"
          style={{ maxHeight: "calc(100vh - 80px)" }}
        >
          {/* Selected Scenario Details */}
          <div className="mb-6">
            <div className="flex items-center gap-3 mb-2">
              <span className="text-xs font-medium text-blue-600 bg-blue-50 px-2 py-1 rounded">
                {scenario.category}
              </span>
              <span className="text-xs text-gray-400">
                Image: {scenario.image}
              </span>
            </div>
            <h2 className="text-xl font-bold text-gray-900">{scenario.name}</h2>
            <p className="text-sm text-gray-600 mt-1">
              {scenario.description}
            </p>
          </div>

          {/* Preview Image */}
          <div className="mb-6">
            <h3 className="text-sm font-semibold text-gray-600 mb-2">
              Input Image
            </h3>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={`${API_BASE}/data/${scenario.image}`}
              alt={scenario.name}
              className="max-w-full rounded-lg border border-gray-200"
              style={{ maxHeight: 400 }}
            />
          </div>

          {/* Run Button */}
          <button
            onClick={handleAnalyze}
            disabled={loading}
            className={`px-6 py-2.5 rounded-lg font-medium text-sm transition-colors mb-6 ${
              loading
                ? "bg-gray-300 text-gray-500 cursor-not-allowed"
                : "bg-blue-600 text-white hover:bg-blue-700 cursor-pointer"
            }`}
          >
            {loading ? (
              <span className="flex items-center gap-2">
                <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                    fill="none"
                  />
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                  />
                </svg>
                Analyzing...
              </span>
            ) : (
              "Run Analysis"
            )}
          </button>

          {/* Error */}
          {error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
              <p className="text-sm text-red-700">{error}</p>
            </div>
          )}

          {/* Result */}
          {result && (
            <div>
              <div className="flex items-center gap-4 mb-4">
                <h3 className="text-lg font-bold text-gray-900">Result</h3>
                <span className="text-xs text-gray-400">
                  {result.processing_time.toFixed(2)}s
                </span>
              </div>
              <ResultDisplay scenario={scenario} result={result} />
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
