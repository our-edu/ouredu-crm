// ECharts options of the dashboards' charts (bar, line, donut,
// heatmap), rendered with frappe-ui's ECharts component so clicks can drill down.
import { PALETTE } from './analytics'

const TEXT = '#7C7C7C'
const LINE = '#EDEDED'

const axisLabel = { color: TEXT, fontSize: 11 }
const truncate = (width) => ({ ...axisLabel, width, overflow: 'truncate' })

function legend(series) {
  return series.length > 1
    ? { bottom: 0, type: 'scroll', icon: 'circle', itemWidth: 8, itemHeight: 8, textStyle: { color: TEXT, fontSize: 11 } }
    : { show: false }
}

// The value of each bar, as in its tooltip. Zero is left out; a label that does
// not fit (a thin stacked part) is hidden.
const valueLabel = (format) => ({
  show: true,
  fontSize: 10,
  formatter: (p) => (p.value ? format(p.value) : ''),
})

// series: [{name, values, color?}]; horizontal = bars along the x axis
export function barOptions({ categories, series, horizontal = false, stacked = false, format = (v) => v }) {
  const categoryAxis = {
    type: 'category',
    data: categories,
    axisLabel: horizontal ? truncate(130) : { ...truncate(90), interval: 0, rotate: categories.length > 8 ? 35 : 0 },
    axisTick: { show: false },
    axisLine: { lineStyle: { color: LINE } },
    inverse: horizontal,
  }
  const valueAxis = {
    type: 'value',
    axisLabel: { ...axisLabel, formatter: (v) => format(v) },
    splitLine: { lineStyle: { color: LINE } },
  }
  return {
    color: PALETTE,
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, valueFormatter: format },
    legend: legend(series),
    // room for the value labels past the end of the bars
    grid: { left: 8, right: horizontal ? 48 : 16, top: 24, bottom: series.length > 1 ? 32 : 8, containLabel: true },
    xAxis: horizontal ? valueAxis : categoryAxis,
    yAxis: horizontal ? categoryAxis : valueAxis,
    series: series.map((s) => ({
      name: s.name,
      type: 'bar',
      stack: stacked ? 'total' : undefined,
      data: s.values,
      barMaxWidth: 26,
      itemStyle: s.color ? { color: s.color } : undefined,
      label: stacked
        ? { ...valueLabel(format), position: 'inside', color: '#FFFFFF' }
        : { ...valueLabel(format), position: horizontal ? 'right' : 'top', color: TEXT },
      labelLayout: { hideOverlap: true },
      emphasis: { focus: 'series' },
    })),
  }
}

export function lineOptions({ categories, series, format = (v) => v }) {
  return {
    color: PALETTE,
    tooltip: { trigger: 'axis', valueFormatter: format },
    legend: legend(series),
    grid: { left: 8, right: 16, top: 16, bottom: series.length > 1 ? 32 : 8, containLabel: true },
    xAxis: { type: 'category', data: categories, boundaryGap: false, axisLabel, axisLine: { lineStyle: { color: LINE } } },
    yAxis: { type: 'value', axisLabel: { ...axisLabel, formatter: (v) => format(v) }, splitLine: { lineStyle: { color: LINE } } },
    series: series.map((s) => ({
      name: s.name,
      type: 'line',
      smooth: true,
      symbolSize: 6,
      data: s.values,
      itemStyle: s.color ? { color: s.color } : undefined,
      areaStyle: s.area ? { opacity: 0.08 } : undefined,
    })),
  }
}

// items: [{name, value, color?}]
export function donutOptions({ items, format = (v) => v }) {
  return {
    color: PALETTE,
    tooltip: { trigger: 'item', formatter: (p) => `${p.name}: ${format(p.value)} (${p.percent}%)` },
    // each part's value next to its name, as in its tooltip
    legend: {
      orient: 'vertical',
      right: 0,
      top: 'middle',
      type: 'scroll',
      icon: 'circle',
      itemWidth: 8,
      itemHeight: 8,
      formatter: (name) => `${name}  {value|${format(items.find((i) => i.name === name)?.value ?? 0)}}`,
      textStyle: { color: TEXT, fontSize: 11, rich: { value: { color: '#383838', fontSize: 11, fontWeight: 600 } } },
    },
    series: [
      {
        type: 'pie',
        radius: ['48%', '72%'],
        center: ['35%', '50%'],
        avoidLabelOverlap: true,
        label: { show: false },
        data: items.map((i) => ({ name: i.name, value: i.value, itemStyle: i.color ? { color: i.color } : undefined })),
      },
    ],
  }
}

// xs, ys: category labels; data: [[xIndex, yIndex, value]]
export function heatmapOptions({ xs, ys, data, format = (v) => v }) {
  const max = Math.max(1, ...data.map((d) => d[2]))
  return {
    tooltip: { formatter: (p) => `${ys[p.value[1]]} · ${xs[p.value[0]]}: <b>${format(p.value[2])}</b>` },
    grid: { left: 8, right: 16, top: 8, bottom: 48, containLabel: true },
    xAxis: { type: 'category', data: xs, axisLabel: { ...axisLabel, rotate: xs.length > 10 ? 45 : 0 }, splitArea: { show: true } },
    yAxis: { type: 'category', data: ys, axisLabel: truncate(130), inverse: true, splitArea: { show: true } },
    visualMap: {
      min: 0,
      max,
      calculable: false,
      orient: 'horizontal',
      left: 'center',
      bottom: 0,
      itemHeight: 120,
      inRange: { color: ['#EEF4FB', '#86B6EF', '#318AD8', '#1C4E80'] },
      textStyle: { color: TEXT, fontSize: 11 },
    },
    series: [{ type: 'heatmap', data, label: { show: data.length <= 120, fontSize: 10 }, emphasis: { itemStyle: { borderColor: '#333', borderWidth: 1 } } }],
  }
}
