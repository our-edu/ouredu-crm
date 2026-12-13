<template>
  <Dialog v-model="show" :options="{ title: __('Summary Report'), size: 'lg' }">
    <template #body-content>
      <div class="flex flex-col gap-5 text-base text-ink-gray-8">
        <!-- team or individuals -->
        <div class="flex flex-col gap-1.5">
          <span class="text-sm text-ink-gray-5">{{ __('Report for') }}</span>
          <TabButtons v-model="scope" :buttons="scopes" class="w-fit" />
        </div>

        <!-- agents -->
        <div v-if="scope === 'individuals'" class="flex flex-col gap-1.5">
          <div class="flex items-center justify-between">
            <span class="text-sm text-ink-gray-5">
              {{ __('Sales agents ({0} selected)', [selected.length]) }}
            </span>
            <div class="flex gap-1">
              <Button variant="ghost" size="sm" :label="__('With calls')" @click="selectWithCalls" />
              <Button variant="ghost" size="sm" :label="__('All')" @click="selected = agents.data.map((a) => a.value)" />
              <Button variant="ghost" size="sm" :label="__('None')" @click="selected = []" />
            </div>
          </div>
          <TextInput v-model="search" :placeholder="__('Search agents')" />
          <div class="max-h-56 overflow-y-auto rounded border px-2 py-1">
            <div v-if="agents.loading" class="py-2 text-ink-gray-5">{{ __('Loading...') }}</div>
            <label
              v-for="agent in shownAgents"
              :key="agent.value"
              class="flex cursor-pointer items-center gap-2 rounded px-1 py-1.5 hover:bg-surface-gray-1"
            >
              <input v-model="selected" type="checkbox" :value="agent.value" class="rounded" />
              <span dir="auto">{{ agent.label }}</span>
              <span v-if="agent.email" class="text-sm text-ink-gray-5">{{ agent.email }}</span>
              <span v-if="!agent.has_calls" class="text-sm text-ink-gray-4">{{ __('no calls') }}</span>
            </label>
          </div>
          <span class="text-sm text-ink-gray-5">{{ __('One report per agent, named after the agent.') }}</span>
        </div>

        <!-- format -->
        <div class="flex flex-col gap-1.5">
          <span class="text-sm text-ink-gray-5">{{ __('Format') }}</span>
          <div class="flex gap-6">
            <Checkbox v-model="formats.xlsx" :label="__('Excel')" />
            <Checkbox v-model="formats.pdf" :label="__('PDF')" />
          </div>
        </div>

        <!-- period -->
        <div class="flex flex-col gap-1.5">
          <span class="text-sm text-ink-gray-5">{{ __('Period') }}</span>
          <DateRangePicker
            class="!w-64"
            :value="period"
            variant="outline"
            :formatter="formatRange"
            @change="(v) => (period = v || defaultPeriod)"
          />
          <Switch v-model="compare" :label="__('Compare with the previous period')" class="!w-auto" />
        </div>

        <div v-if="progress" class="text-sm text-ink-gray-5">{{ progress }}</div>
      </div>
    </template>
    <template #actions>
      <Button
        variant="solid"
        class="w-full"
        :label="running ? __('Generating...') : __('Generate')"
        :loading="running"
        :disabled="!canGenerate"
        @click="generate"
      />
    </template>
  </Dialog>
</template>
<script setup>
// Calls summary report (ouredu_fcrm_customizations api/calls_summary.py): one report
// for the team, or one per selected agent, as Excel and / or PDF. A background job
// builds the files; they download when it tells the page they are ready.
import { globalStore } from '@/stores/global'
import { formatRange } from '@/utils/dashboard'
import {
  Checkbox,
  DateRangePicker,
  Dialog,
  Switch,
  TabButtons,
  TextInput,
  call,
  createResource,
  toast,
} from 'frappe-ui'
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'

const API = 'ouredu_fcrm_customizations.api.calls_summary'

const props = defineProps({
  fromDate: { type: String, default: null },
  toDate: { type: String, default: null },
})
const show = defineModel({ type: Boolean, default: false })

const scopes = [
  { label: __('Team'), value: 'team' },
  { label: __('Individuals'), value: 'individuals' },
]
const scope = ref('team')
const formats = reactive({ xlsx: true, pdf: false })
const compare = ref(false)
const defaultPeriod = computed(() => (props.fromDate ? `${props.fromDate},${props.toDate}` : null))
const period = ref(defaultPeriod.value)
const [fromDate, toDate] = [computed(() => period.value?.split(',')[0]), computed(() => period.value?.split(',')[1])]

// --- agents ------------------------------------------------------------------

const agents = createResource({
  url: `${API}.get_agents`,
  makeParams: () => ({ from_date: fromDate.value, to_date: toDate.value }),
})
const selected = ref([])
const search = ref('')
const shownAgents = computed(() =>
  (agents.data || []).filter((a) => a.label.toLowerCase().includes(search.value.toLowerCase())),
)

function selectWithCalls() {
  selected.value = (agents.data || []).filter((a) => a.has_calls).map((a) => a.value)
}

watch(show, (open) => {
  if (!open) return
  period.value = defaultPeriod.value
  agents.reload()
})
watch(period, () => show.value && agents.reload())

// --- generate ----------------------------------------------------------------

const job = ref(null)
const progress = ref('')
const running = computed(() => Boolean(job.value))
const chosenFormats = computed(() => Object.keys(formats).filter((f) => formats[f]))
const canGenerate = computed(
  () =>
    !running.value &&
    period.value &&
    chosenFormats.value.length &&
    (scope.value === 'team' || selected.value.length),
)

async function generate() {
  progress.value = __('Generating the report...')
  try {
    job.value = await call(`${API}.generate`, {
      scope: scope.value,
      agents: scope.value === 'individuals' ? selected.value : [],
      formats: chosenFormats.value,
      from_date: fromDate.value,
      to_date: toDate.value,
      compare: compare.value ? 1 : 0,
    })
  } catch (e) {
    progress.value = ''
    toast.error(e.messages?.[0] || e.message)
  }
}

// --- job events ----------------------------------------------------------------

const { $socket } = globalStore()
const events = {
  calls_summary_progress: ({ done, total }) => {
    progress.value = __('Generated {0} of {1}...', [done, total])
  },
  calls_summary_ready: ({ file_url, file_name }) => {
    download(file_url, file_name)
    finish()
    toast.success(__('Summary report downloaded'))
  },
  calls_summary_failed: ({ error }) => {
    finish()
    toast.error(error)
  },
}
for (const [event, handler] of Object.entries(events)) {
  $socket.on(event, (data) => data.job === job.value && handler(data))
}
onBeforeUnmount(() => Object.keys(events).forEach((event) => $socket.off(event)))

function finish() {
  job.value = null
  progress.value = ''
}

function download(url, fileName) {
  const link = Object.assign(document.createElement('a'), { href: url, download: fileName })
  document.body.appendChild(link)
  link.click()
  link.remove()
}
</script>
