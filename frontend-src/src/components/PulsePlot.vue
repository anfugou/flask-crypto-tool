<script setup>
import { computed, ref } from "vue";

const props = defineProps({
  data: { type: Array, required: true },
  height: { type: Number, default: 200 },
});

const H = 200;
const W = 1000;
const PAD_T = 16;
const PAD_B = 12;

const max = computed(() => Math.max(...props.data.map((d) => Math.max(d.enc, d.dec))) * 1.12 || 1);

const x = (i) => (i / (props.data.length - 1)) * W;
const y = (v) => H - PAD_B - (v / max.value) * (H - PAD_T - PAD_B);

function line(key) {
  return props.data.map((d, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)},${y(d[key]).toFixed(1)}`).join(" ");
}
const encLine = computed(() => line("enc"));
const decLine = computed(() => line("dec"));
const areaPath = computed(() => `${encLine.value} L${W},${y(0)} L0,${y(0)} Z`);

const hover = ref(-1);
const wrap = ref(null);

function onMove(e) {
  const box = wrap.value?.getBoundingClientRect();
  if (!box) return;
  const ratio = Math.min(1, Math.max(0, (e.clientX - box.left) / box.width));
  hover.value = Math.round(ratio * (props.data.length - 1));
}

const readout = computed(() => (hover.value >= 0 ? props.data[hover.value] : null));
const readoutLeft = computed(() => {
  if (!readout.value) return "0%";
  const pct = (hover.value / (props.data.length - 1)) * 100;
  return `${Math.min(88, Math.max(4, pct))}%`;
});

const peak = computed(() => Math.max(...props.data.map((d) => d.enc)));
</script>

<template>
  <div ref="wrap" class="plot" :style="{ height: height + 'px' }" @mousemove="onMove" @mouseleave="hover = -1">
    <svg :viewBox="`0 0 ${W} ${H}`" preserveAspectRatio="none" class="plot-svg" aria-hidden="true">
      <line v-for="g in [0.25, 0.5, 0.75]" :key="g" :x1="0" :x2="W" :y1="PAD_T + g * (H - PAD_T - PAD_B)" :y2="PAD_T + g * (H - PAD_T - PAD_B)" class="grid" vector-effect="non-scaling-stroke" />
      <path :d="areaPath" class="area" />
      <path :d="decLine" class="l-dec" vector-effect="non-scaling-stroke" />
      <path :d="encLine" class="l-enc" vector-effect="non-scaling-stroke" />
      <g v-if="hover >= 0">
        <line :x1="x(hover)" :x2="x(hover)" :y1="4" :y2="H - 4" class="cross" vector-effect="non-scaling-stroke" />
        <circle :cx="x(hover)" :cy="y(data[hover].enc)" r="2.6" class="dot-enc" vector-effect="non-scaling-stroke" />
        <circle :cx="x(hover)" :cy="y(data[hover].dec)" r="2.2" class="dot-dec" vector-effect="non-scaling-stroke" />
      </g>
      <rect
        v-for="(d, i) in data"
        :key="'f' + i"
        v-show="d.fail > 6"
        :x="x(i) - 1.2"
        :y="H - PAD_B - Math.min(22, d.fail)"
        :width="2.4"
        :height="Math.min(22, d.fail)"
        class="fail-tick"
      />
    </svg>

    <div v-if="readout" class="plot-readout" :style="{ left: readoutLeft }">
      <div class="rr-t mono">{{ String(Math.floor(readout.h)).padStart(2, "0") }}:{{ readout.h % 1 ? "30" : "00" }}</div>
      <div class="rr"><i style="background: var(--kraft)" />加密 <b class="mono">{{ readout.enc }}</b></div>
      <div class="rr"><i style="background: var(--slate)" />解密 <b class="mono">{{ readout.dec }}</b></div>
      <div class="rr"><i style="background: var(--seal)" />失败 <b class="mono">{{ readout.fail }}</b></div>
    </div>

    <div class="plot-max mono">峰值 {{ peak.toLocaleString("en-US") }} / 30min</div>
  </div>
</template>

<style scoped>
.plot {
  position: relative;
  width: 100%;
  cursor: crosshair;
}
.plot-svg {
  display: block;
  width: 100%;
  height: 100%;
}
.grid {
  stroke: var(--line);
  stroke-width: 1;
}
.area {
  fill: var(--kraft);
  opacity: 0.07;
}
.l-enc {
  fill: none;
  stroke: var(--kraft);
  stroke-width: 1.25;
}
.l-dec {
  fill: none;
  stroke: var(--slate);
  stroke-width: 1;
  opacity: 0.75;
}
.cross {
  stroke: var(--line-3);
  stroke-width: 1;
  stroke-dasharray: 2 3;
}
.dot-enc {
  fill: var(--kraft);
}
.dot-dec {
  fill: var(--slate);
}
.fail-tick {
  fill: var(--seal);
  opacity: 0.72;
}
.plot-readout {
  position: absolute;
  top: 8px;
  transform: translateX(-50%);
  min-width: 132px;
  padding: 7px 9px;
  background: var(--ink-2);
  border: 1px solid var(--line-3);
  pointer-events: none;
  display: grid;
  gap: 2px;
}
.rr-t {
  font-size: 10px;
  color: var(--paper-faint);
  letter-spacing: 0.1em;
  margin-bottom: 2px;
}
.rr {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 10.5px;
  color: var(--paper-dim);
}
.rr i {
  width: 8px;
  height: 2px;
}
.rr b {
  margin-left: auto;
  color: var(--paper);
  font-weight: 400;
}
.plot-max {
  position: absolute;
  right: 0;
  top: -2px;
  font-size: 9.5px;
  letter-spacing: 0.1em;
  color: var(--paper-faint);
}
</style>
