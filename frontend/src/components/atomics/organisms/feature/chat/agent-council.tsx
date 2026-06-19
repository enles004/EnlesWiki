"use client";

import { useRef, useEffect, useCallback } from "react";
import { PipelineState, AGENT_META } from "@/types/pipeline.types";
import {
  AGENT_SPRITES,
  SpriteGrid,
} from "@/components/atomics/agents/sprites";
import { ChevronDown, ChevronUp } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface AgentCouncilProps {
  state: PipelineState;
  onToggle: () => void;
}

const CW = 480;
const CH = 320;
const CX = 240;
const CY = 170;
const SCALE = 2;
const SPRITE_SIZE = 16;

interface AgentLayout {
  id: string;
  x: number;
  y: number;
  col: string;
  colL: string;
  sp: SpriteGrid;
  emoji: string;
}

const AGENTS: AgentLayout[] = [
  { id: "faris", x: CX, y: CY - 80, col: "#e8a040", colL: "#ffd080", sp: AGENT_SPRITES.faris.sprite, emoji: "🐱" },
  { id: "zed", x: CX - 130, y: CY - 15, col: "#30d060", colL: "#70ff90", sp: AGENT_SPRITES.zed.sprite, emoji: "🦀" },
  { id: "gnar", x: CX - 135, y: CY + 70, col: "#f0d060", colL: "#ffee90", sp: AGENT_SPRITES.gnar.sprite, emoji: "🫧" },
  { id: "sett", x: CX, y: CY + 95, col: "#ff6644", colL: "#ff9977", sp: AGENT_SPRITES.sett.sprite, emoji: "📁" },
  { id: "shen", x: CX + 135, y: CY + 65, col: "#44bbee", colL: "#88ddff", sp: AGENT_SPRITES.shen.sprite, emoji: "🐦" },
  { id: "hwei", x: CX + 130, y: CY - 10, col: "#b060f0", colL: "#d0a0ff", sp: AGENT_SPRITES.hwei.sprite, emoji: "🟢" },
];

function drawSp(
  ctx: CanvasRenderingContext2D,
  grid: SpriteGrid,
  cx: number,
  cy: number,
  cs: number,
  flip: boolean,
) {
  const rows = grid.length;
  const cols = grid[0].length;
  const ox = cx - (cols * cs) / 2;
  const oy = cy - (rows * cs) / 2;
  for (let r = 0; r < rows; r++) {
    for (let cl = 0; cl < cols; cl++) {
      const ci = flip ? grid[r][cols - 1 - cl] : grid[r][cl];
      if (!ci) continue;
      ctx.fillStyle = ci;
      ctx.fillRect(Math.floor(ox + cl * cs), Math.floor(oy + r * cs), cs, cs);
    }
  }
}

function drawRoom(ctx: CanvasRenderingContext2D, tk: number) {
  ctx.fillStyle = "#181c2e";
  ctx.fillRect(0, 0, CW, CH);
  ctx.fillStyle = "#222840";
  ctx.fillRect(0, 0, CW, 110);
  ctx.fillStyle = "#2a3050";
  ctx.fillRect(0, 108, CW, 2);
  ctx.fillStyle = "#2266aa";
  ctx.fillRect(180, 20, 120, 65);
  ctx.fillStyle = "#3388cc";
  ctx.fillRect(182, 22, 56, 61);
  ctx.fillStyle = "#2266aa";
  ctx.fillRect(240, 20, 2, 65);
  ctx.fillRect(180, 52, 120, 2);
  const stars: [number, number][] = [
    [198, 32],
    [215, 60],
    [255, 38],
    [275, 58],
  ];
  stars.forEach(([sx, sy], i) => {
    ctx.fillStyle = `rgba(255,255,255,${0.4 + Math.sin(tk * 0.04 + i) * 0.3})`;
    ctx.fillRect(sx, sy, 2, 2);
  });
  ctx.fillStyle = "#ffeedd";
  ctx.fillRect(275, 26, 8, 8);
  ctx.fillStyle = "#222840";
  ctx.fillRect(277, 26, 6, 6);
  ctx.fillStyle = "#1e2240";
  for (let ry = 0; ry < 5; ry++) {
    for (let rx = 0; rx < 8; rx++) {
      if ((rx + ry) % 2 === 0) ctx.fillRect(140 + rx * 24, 115 + ry * 22, 24, 22);
    }
  }
  ctx.fillStyle = "#3a2040";
  ctx.fillRect(15, 65, 8, 35);
  ctx.fillStyle = "#30a050";
  ctx.fillRect(10, 42, 8, 28);
  ctx.fillRect(18, 35, 7, 38);
  ctx.fillRect(24, 48, 5, 24);
  ctx.fillStyle = "#50e070";
  ctx.fillRect(12, 38, 4, 6);
  ctx.fillRect(20, 30, 4, 6);
}

function drawTable(ctx: CanvasRenderingContext2D) {
  ctx.fillStyle = "#10141e";
  ctx.beginPath();
  ctx.ellipse(CX, CY + 10, 155, 65, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#3a4060";
  ctx.beginPath();
  ctx.ellipse(CX, CY + 3, 150, 60, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#4a5070";
  ctx.beginPath();
  ctx.ellipse(CX, CY + 2, 150, 28, 0, 0, Math.PI);
  ctx.fill();
  ctx.fillStyle = "#2e3450";
  ctx.fillRect(CX - 50, CY - 8, 8, 6);
  ctx.fillStyle = "#ff8844";
  ctx.fillRect(CX - 49, CY - 7, 6, 4);
  ctx.fillStyle = "#2e3450";
  ctx.fillRect(CX + 42, CY + 5, 7, 5);
  ctx.fillStyle = "#80e0a0";
  ctx.fillRect(CX + 43, CY + 6, 5, 3);
  ctx.fillStyle = "#dde0f0";
  ctx.fillRect(CX - 8, CY - 6, 16, 10);
  ctx.fillStyle = "#8890b0";
  ctx.fillRect(CX - 7, CY - 5, 12, 1);
  ctx.fillRect(CX - 7, CY - 3, 8, 1);
  ctx.fillRect(CX - 7, CY - 1, 10, 1);
  ctx.fillStyle = "#7c5cbf";
  ctx.fillRect(CX - 35, CY + 16, 18, 2);
}

function drawLookLines(
  ctx: CanvasRenderingContext2D,
  lookIdx: number,
) {
  if (lookIdx < 0) return;
  const tgt = AGENTS[lookIdx];
  ctx.strokeStyle = "rgba(255,255,255,0.07)";
  ctx.lineWidth = 1;
  ctx.setLineDash([2, 5]);
  AGENTS.forEach((s, i) => {
    if (i === lookIdx) return;
    ctx.beginPath();
    ctx.moveTo(s.x, s.y);
    ctx.lineTo(tgt.x, tgt.y);
    ctx.stroke();
  });
  ctx.setLineDash([]);
}

function drawAgent(
  ctx: CanvasRenderingContext2D,
  i: number,
  tk: number,
  speakingIdx: number,
  workingIdxs: number[],
  lookIdx: number,
  isDone: boolean,
) {
  const a = AGENTS[i];
  const isSp = speakingIdx === i;
  const isWk = workingIdxs.includes(i);
  const isLook = lookIdx === i;
  const bob = isSp
    ? Math.sin(tk * 0.08) * 3
    : isWk
      ? Math.sin(tk * 0.12) * 1.5
      : 0;
  const ax = a.x;
  const ay = a.y + bob;

  ctx.fillStyle = "#2a3050";
  ctx.fillRect(ax - 10, ay + 18, 20, 5);
  ctx.fillRect(ax - 11, ay + 2, 2, 22);
  ctx.fillRect(ax + 9, ay + 2, 2, 22);
  ctx.fillRect(ax - 10, ay - 5, 2, 25);
  ctx.fillRect(ax + 8, ay - 5, 2, 25);

  if (isSp || isWk) {
    ctx.save();
    ctx.globalAlpha = 0.1 + Math.sin(tk * 0.06) * 0.05;
    ctx.fillStyle = a.col;
    ctx.beginPath();
    ctx.arc(ax, ay, 28, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  const flip = ax > CX;
  drawSp(ctx, a.sp, ax, ay, SCALE, flip);

  if (isSp) {
    const sy = ay - 24 + Math.sin(tk * 0.12) * 2;
    ctx.fillStyle = "#ffd700";
    ctx.fillRect(ax + 10, sy, 4, 4);
    ctx.fillRect(ax + 9, sy + 1, 1, 2);
    ctx.fillRect(ax + 14, sy + 1, 1, 2);
    ctx.fillRect(ax + 11, sy - 1, 2, 1);
  }
  if (isWk) {
    const sy = ay - 22 + Math.sin(tk * 0.12) * 2;
    ctx.fillStyle = "#80e0a0";
    ctx.fillRect(ax + 10, sy, 3, 3);
    ctx.fillRect(ax + 9, sy + 1, 1, 1);
    ctx.fillRect(ax + 13, sy + 1, 1, 1);
  }
  if (isDone) {
    ctx.fillStyle = "#60ee90";
    ctx.fillRect(ax + 12, ay - 20, 5, 4);
    ctx.fillRect(ax + 11, ay - 19, 1, 2);
    ctx.fillRect(ax + 17, ay - 19, 1, 2);
  }

  ctx.font = "bold 7px monospace";
  ctx.fillStyle = isLook ? a.colL : "#667090";
  ctx.textAlign = "center";
  const name = AGENT_META[a.id]?.name ?? a.id;
  ctx.fillText(a.emoji + " " + name, ax, ay + 30);
}

function drawBubble(
  ctx: CanvasRenderingContext2D,
  bubbleAgentIdx: number,
  text: string,
  tk: number,
) {
  if (bubbleAgentIdx < 0 || !text) return;
  const a = AGENTS[bubbleAgentIdx];
  const bx = a.x;
  const by = a.y - 35;
  ctx.font = "bold 6px monospace";
  const tw = ctx.measureText(text).width;
  const pw = tw + 14;
  const bh = 14;

  ctx.fillStyle = "#1e2240";
  ctx.strokeStyle = a.col;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.roundRect(bx - pw / 2, by - bh, pw, bh, 4);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = a.col + "15";
  ctx.fillRect(bx - pw / 2 + 1, by - bh + 1, pw - 2, bh / 2);

  ctx.fillStyle = "#1e2240";
  ctx.beginPath();
  ctx.moveTo(bx - 4, by);
  ctx.lineTo(bx, by + 6);
  ctx.lineTo(bx + 4, by);
  ctx.fill();
  ctx.strokeStyle = a.col;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(bx - 4, by);
  ctx.lineTo(bx, by + 6);
  ctx.lineTo(bx + 4, by);
  ctx.stroke();

  const vis = Math.min(Math.floor(tk * 0.15), text.length);
  ctx.fillStyle = "#f0f0ff";
  ctx.textAlign = "center";
  ctx.fillText(text.substring(0, vis), bx, by - bh / 2 + 3);

  if (vis < text.length && Math.floor(tk * 0.08) % 2 === 0) {
    const cw = ctx.measureText(text.substring(0, vis)).width;
    ctx.fillStyle = a.colL;
    ctx.fillRect(bx + cw / 2 + 2, by - bh + 3, 2, 8);
  }
}

function drawProgress(
  ctx: CanvasRenderingContext2D,
  pct: number,
  msg: string,
  isDone: boolean,
) {
  if (pct <= 0 && !msg) return;
  const bw = 180;
  const bx = (CW - bw) / 2;
  const by = CH - 16;
  ctx.fillStyle = "#10141e";
  ctx.fillRect(bx - 1, by - 1, bw + 2, 8);
  ctx.fillStyle = "#1e2240";
  ctx.fillRect(bx, by, bw, 6);
  const fw = (bw * Math.min(pct, 100)) / 100;
  if (fw > 0) {
    const g = ctx.createLinearGradient(bx, 0, bx + fw, 0);
    g.addColorStop(0, "#7c5cbf");
    g.addColorStop(1, "#b088e8");
    ctx.fillStyle = g;
    ctx.fillRect(bx, by, fw, 6);
    ctx.fillStyle = "#c8a0f040";
    ctx.fillRect(bx, by, fw, 2);
  }
  ctx.font = "bold 6px monospace";
  ctx.fillStyle = isDone ? "#60ee90" : "#b0b8d0";
  ctx.textAlign = "center";
  ctx.fillText(msg, CW / 2, by - 4);
}

function deriveScene(state: PipelineState) {
  const { steps, isRunning } = state;
  let speakingIdx = -1;
  const workingIdxs: number[] = [];
  let lookIdx = -1;
  let bubbleAgentIdx = -1;
  let bubbleText = "";
  let progressPct = 0;
  let progressMsg = "";
  let isDone = false;

  const completedCount = steps.filter(
    (s) => s.status === "completed",
  ).length;
  const totalSteps = steps.length || 6;

  if (!isRunning && steps.length > 0 && steps.every((s) => s.status === "completed")) {
    isDone = true;
    progressPct = 100;
    progressMsg = "✓ Hoàn thành!";
    return {
      speakingIdx,
      workingIdxs,
      lookIdx,
      bubbleAgentIdx,
      bubbleText,
      progressPct,
      progressMsg,
      isDone,
    };
  }

  const runningStep = steps.find((s) => s.status === "running");
  if (runningStep) {
    const aIdx = AGENTS.findIndex((a) => a.id === runningStep.agentId);
    if (aIdx >= 0) {
      speakingIdx = aIdx;
      lookIdx = aIdx;
      bubbleAgentIdx = aIdx;
      bubbleText = runningStep.progressMessage || runningStep.label;
    }
    workingIdxs.push(aIdx);
  }

  steps.forEach((s) => {
    if (s.status === "running") {
      const aIdx = AGENTS.findIndex((a) => a.id === s.agentId);
      if (aIdx >= 0 && !workingIdxs.includes(aIdx)) {
        workingIdxs.push(aIdx);
      }
    }
  });

  progressPct = (completedCount / totalSteps) * 100;
  if (runningStep) {
    const meta = AGENT_META[runningStep.agentId];
    progressMsg = meta
      ? `${meta.icon} ${meta.name} đang làm việc...`
      : "Đang xử lý...";
  } else if (completedCount > 0) {
    progressMsg = `${completedCount}/${totalSteps} hoàn thành`;
  }

  return {
    speakingIdx,
    workingIdxs,
    lookIdx,
    bubbleAgentIdx,
    bubbleText,
    progressPct,
    progressMsg,
    isDone,
  };
}

export function AgentCouncil({ state, onToggle }: AgentCouncilProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const frameRef = useRef<number>(0);
  const tickRef = useRef<number>(0);
  const sceneRef = useRef(deriveScene(state));
  const stateRef = useRef(state);

  stateRef.current = state;
  sceneRef.current = deriveScene(state);

  const renderFrame = useCallback(() => {
    const ctx = canvasRef.current?.getContext("2d");
    if (!ctx) return;
    tickRef.current++;
    const tk = tickRef.current;
    const scene = sceneRef.current;

    ctx.clearRect(0, 0, CW, CH);
    ctx.imageSmoothingEnabled = false;

    drawRoom(ctx, tk);
    drawTable(ctx);
    drawLookLines(ctx, scene.lookIdx);
    for (let i = 0; i < AGENTS.length; i++) {
      drawAgent(
        ctx,
        i,
        tk,
        scene.speakingIdx,
        scene.workingIdxs,
        scene.lookIdx,
        scene.isDone,
      );
    }
    drawBubble(ctx, scene.bubbleAgentIdx, scene.bubbleText, tk);
    drawProgress(ctx, scene.progressPct, scene.progressMsg, scene.isDone);

    if (!scene.isDone) {
      frameRef.current = requestAnimationFrame(renderFrame);
    }
  }, []);

  useEffect(() => {
    frameRef.current = requestAnimationFrame(renderFrame);
    return () => cancelAnimationFrame(frameRef.current);
  }, [renderFrame]);

  useEffect(() => {
    if (state.isRunning) {
      cancelAnimationFrame(frameRef.current);
      frameRef.current = requestAnimationFrame(renderFrame);
    }
  }, [state.isRunning, renderFrame]);

  const { steps, isRunning, isCollapsed } = state;
  const completedCount = steps.filter((s) => s.status === "completed").length;

  if (steps.length === 0) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      className="mb-3 rounded-lg border border-white/10 bg-white/[0.03] overflow-hidden"
    >
      <button
        onClick={onToggle}
        aria-label="Toggle agent council"
        aria-expanded={!isCollapsed}
        className="flex w-full items-center gap-2 px-3 py-2 text-left hover:bg-white/[0.04] transition-colors"
      >
        <span className="relative flex h-2 w-2">
          {isRunning && (
            <span className="absolute inline-flex h-full w-full rounded-full bg-violet-400 opacity-75 animate-ping" />
          )}
          <span
            className={`relative inline-flex h-2 w-2 rounded-full ${isRunning ? "bg-violet-500" : "bg-emerald-500"}`}
          />
        </span>

        <span className="text-xs text-white/60 font-mono">
          {isRunning
            ? "Agents đang làm việc..."
            : `Hoàn thành — ${completedCount} agents`}
        </span>

        <div className="flex-1 h-0.5 rounded-full bg-white/10 overflow-hidden mx-2">
          <motion.div
            className="h-full bg-violet-500 rounded-full"
            initial={{ width: 0 }}
            animate={{
              width: `${steps.length > 0 ? (completedCount / steps.length) * 100 : 0}%`,
            }}
            transition={{ duration: 0.4, ease: "easeOut" }}
          />
        </div>

        {isCollapsed ? (
          <ChevronDown className="h-3 w-3 text-white/40" />
        ) : (
          <ChevronUp className="h-3 w-3 text-white/40" />
        )}
      </button>

      <AnimatePresence>
        {!isCollapsed && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="flex justify-center px-2 pb-2">
              <canvas
                ref={canvasRef}
                width={CW}
                height={CH}
                style={{
                  width: "100%",
                  maxWidth: CW * SCALE,
                  imageRendering: "pixelated",
                  borderRadius: 6,
                }}
              />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
