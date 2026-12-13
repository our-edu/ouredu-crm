<template>
  <div class="overflow-x-auto">
    <table class="w-full text-base">
      <thead>
        <tr class="border-b text-left text-sm text-ink-gray-5">
          <th
            v-for="col in columns"
            :key="col.key"
            class="whitespace-nowrap px-4 py-2 font-normal"
            :class="col.align === 'right' ? 'text-right' : ''"
          >
            {{ col.label }}
          </th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(row, i) in rows" :key="i" class="border-b last:border-0 hover:bg-surface-gray-1">
          <td
            v-for="col in columns"
            :key="col.key"
            class="px-4 py-2 text-ink-gray-8"
            :class="[
              col.wrap ? 'min-w-48 max-w-md whitespace-normal break-words' : 'whitespace-nowrap',
              col.align === 'right' ? 'text-right' : '',
              drillOf(row, col) ? 'cursor-pointer underline decoration-dotted underline-offset-4' : '',
            ]"
            :style="heatStyle(row, col)"
            @click="onCell(row, col)"
          >
            {{ formatCell(row, col) }}
          </td>
        </tr>
      </tbody>
      <tfoot v-if="totals">
        <tr class="border-t font-medium text-ink-gray-9">
          <td
            v-for="col in columns"
            :key="col.key"
            class="whitespace-nowrap px-4 py-2"
            :class="col.align === 'right' ? 'text-right' : ''"
          >
            {{ col.key === columns[0].key ? __('Total') : formatCell(totals, col) }}
          </td>
        </tr>
      </tfoot>
    </table>
  </div>
</template>
<script setup>
// Table of the dashboards; a cell is clickable when `drill(row, col)` returns
// a drill-down ({doctype, filters}: opens that list) or a function (called),
// `heat: true` columns are shaded by their value and `wrap: true` ones wrap long text.
import { FORMATS, openDrill } from './analytics'
import { registerWithCard } from './cardExport'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  // [{key, label, format?: number|percent|duration|text, align?, heat?, wrap?}]
  columns: { type: Array, required: true },
  rows: { type: Array, required: true },
  totals: { type: Object, default: null },
  drill: { type: Function, default: () => null },
})
const router = useRouter()

// for the card's "Download as Excel"
registerWithCard('table', () => ({ columns: props.columns, rows: props.rows, totals: props.totals }))

const maxima = computed(() => {
  const out = {}
  for (const col of props.columns.filter((c) => c.heat)) {
    out[col.key] = Math.max(1, ...props.rows.map((r) => Number(r[col.key]) || 0))
  }
  return out
})

function formatCell(row, col) {
  const value = row[col.key]
  if (!col.format || col.format === 'text') return value ?? '-'
  return FORMATS[col.format](value)
}

function drillOf(row, col) {
  return props.drill(row, col)
}

function onCell(row, col) {
  const drill = drillOf(row, col)
  if (typeof drill === 'function') drill()
  else if (drill) openDrill(drill, router)
}

function heatStyle(row, col) {
  if (!col.heat) return {}
  const ratio = (Number(row[col.key]) || 0) / maxima.value[col.key]
  return ratio ? { backgroundColor: `rgba(49, 138, 216, ${(0.08 + 0.42 * ratio).toFixed(2)})` } : {}
}
</script>
