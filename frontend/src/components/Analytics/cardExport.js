// Downloads of a dashboard card (ChartCard): its chart as an image, its table or
// the chart's data as an Excel file. The chart and the table of a card register
// themselves with the card (provide / inject), so the card's menu knows what it can
// download.
import { getInstanceByDom } from 'echarts'
import { inject, onBeforeUnmount } from 'vue'

export const CARD_EXPORT = Symbol('cardExport')

// Register what a chart / table can give its card: `kind` = 'chart' | 'table'.
export function registerWithCard(kind, source) {
  const card = inject(CARD_EXPORT, null)
  if (!card) return
  card[kind] = source
  onBeforeUnmount(() => {
    if (card[kind] === source) card[kind] = null
  })
}

// --- Excel -------------------------------------------------------------------

// {columns, rows} of a chart's data, from its ECharts options
export function chartTable(options) {
  const series = options?.series || []
  const first = series[0]
  if (!first) return null
  if (first.type === 'pie') {
    return { columns: [__('Name'), __('Value')], rows: first.data.map((d) => [d.name, d.value]) }
  }
  if (first.type === 'heatmap') {
    const xs = options.xAxis.data
    const rows = options.yAxis.data.map((y) => [y, ...xs.map(() => 0)])
    for (const [x, y, value] of first.data) rows[y][x + 1] = value
    return { columns: ['', ...xs], rows }
  }
  const axis = [options.xAxis, options.yAxis].flat().find((a) => a?.type === 'category')
  const categories = axis?.data || []
  return {
    columns: ['', ...series.map((s) => s.name || __('Value'))],
    rows: categories.map((category, i) => [category, ...series.map((s) => valueOf(s.data[i]))]),
  }
}

// {columns, rows} of a DataTable: raw values, with the unit in the header
export function tableData({ columns, rows, totals }) {
  const unit = { percent: ' (%)', duration: ` (${__('seconds')})` }
  return {
    columns: columns.map((c) => `${c.label}${unit[c.format] || ''}`),
    rows: [...rows, ...(totals ? [{ ...totals, [columns[0].key]: __('Total') }] : [])].map((row) =>
      columns.map((c) => row[c.key] ?? ''),
    ),
  }
}

// `title` names the file, `sheet` the sheet (Excel cuts sheet names at 31 characters)
export async function downloadXlsx(title, { columns, rows }, sheet = title) {
  const response = await fetch('/api/method/crm.api.export.download_xlsx', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Frappe-CSRF-Token': window.csrf_token },
    body: JSON.stringify({ title, columns, rows, sheet }),
  })
  if (!response.ok) throw new Error(__('Could not download the Excel file'))
  saveBlob(await response.blob(), `${title}.xlsx`)
}

// --- image -------------------------------------------------------------------

// PNG of a chart, under the card's title and subtitle (the period, the filters),
// so the image keeps its context once shared. `fileTitle` names the file.
export async function downloadChartImage(element, title, subtitle, fileTitle = title) {
  const chart = element && getInstanceByDom(element)
  if (!chart) return
  const image = await loadImage(chart.getDataURL({ type: 'svg', backgroundColor: '#FFFFFF' }))

  const scale = 2
  const padding = 24
  const header = subtitle ? 64 : 44
  const canvas = document.createElement('canvas')
  canvas.width = (image.width + padding * 2) * scale
  canvas.height = (image.height + header + padding) * scale
  const ctx = canvas.getContext('2d')
  ctx.scale(scale, scale)
  ctx.fillStyle = '#FFFFFF'
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  ctx.fillStyle = '#171717'
  ctx.font = '600 15px Inter, sans-serif'
  ctx.fillText(title, padding, padding + 6)
  if (subtitle) {
    ctx.fillStyle = '#7C7C7C'
    ctx.font = '12px Inter, sans-serif'
    ctx.fillText(subtitle, padding, padding + 28)
  }
  ctx.drawImage(image, padding, header)

  canvas.toBlob((blob) => saveBlob(blob, `${fileTitle}.png`), 'image/png')
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => resolve(image)
    image.onerror = reject
    image.src = src
  })
}

function saveBlob(blob, fileName) {
  const url = URL.createObjectURL(blob)
  const link = Object.assign(document.createElement('a'), { href: url, download: fileName.replace(/[\\/:*?"<>|]/g, ' ') })
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function valueOf(item) {
  return item !== null && typeof item === 'object' ? item.value : item ?? ''
}
