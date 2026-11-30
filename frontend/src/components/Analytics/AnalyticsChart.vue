<template>
  <!-- frappe-ui's ECharts has two root nodes: size it through a wrapper -->
  <div class="w-full" :style="{ height: `${height}px` }">
    <ECharts
      :key="renderKey"
      :options="options"
      :events="{ click: onClick }"
      :class="`h-full w-full px-2 py-2 ${clickable ? 'cursor-pointer' : ''}`"
    />
  </div>
</template>
<script setup>
// frappe-ui's ECharts with a click event (frappe-ui's AxisChart / DonutChart don't
// expose clicks): emits `select` with {dataIndex, seriesIndex, data} of the clicked
// bar / point / slice / cell.
import { ECharts } from 'frappe-ui'
import { ref, watch } from 'vue'

const props = defineProps({
  options: { type: Object, required: true },
  height: { type: Number, default: 300 },
  clickable: { type: Boolean, default: true },
})
const emit = defineEmits(['select'])

// re-create the chart when the kind of chart changes (bar -> donut ...)
const renderKey = ref(0)
watch(
  () => JSON.stringify((props.options.series || []).map((s) => s.type)),
  () => renderKey.value++,
)

function onClick(params) {
  emit('select', { dataIndex: params.dataIndex, seriesIndex: params.seriesIndex, data: params.data })
}
</script>
