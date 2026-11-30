<template>
  <div class="flex flex-col gap-3">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <div class="text-lg font-semibold text-ink-gray-9">{{ __('Answers Analysis') }}</div>
        <div class="text-sm text-ink-gray-5">
          {{ __('How the leads of a form answered its questions, and the MQL rate of each answer. Contact details are not included.') }}
        </div>
      </div>
      <FormControl
        v-if="answers.data?.forms?.length"
        v-model="form"
        type="select"
        class="w-72"
        :options="answers.data.forms.map((f) => ({ label: `${f.form_name || f.name} (${f.leads})`, value: f.name }))"
      />
    </div>
    <div v-if="answers.loading && !answers.data" class="rounded-md border p-8 text-center text-base text-ink-gray-5">
      {{ __('Loading...') }}
    </div>
    <div v-else-if="!answers.data?.questions?.length" class="rounded-md border p-8 text-center text-base text-ink-gray-5">
      {{ __('No answers for these filters') }}
    </div>
    <template v-else>
      <div class="text-sm text-ink-gray-5">
        {{ __('{0} leads, {1} evaluated', [answers.data.leads, answers.data.evaluated]) }}
        <span v-if="!answers.data.evaluated">
          · {{ __('This form has no evaluated leads: give it an evaluation template to see MQL rates.') }}
        </span>
      </div>
      <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <ChartCard
          v-for="q in answers.data.questions"
          :key="q.question"
          :title="q.label"
          :subtitle="questionSubtitle(q)"
        >
          <DataTable :columns="columns" :rows="q.answers" :drill="(row, col) => drill(q, row, col)" />
        </ChartCard>
      </div>
    </template>
  </div>
</template>
<script setup>
// Answers analysis of a lead form (marketing_dashboard.get_answers): per question,
// each answer's leads, share, MQL rate and average score. A number opens its leads.
import ChartCard from '@/components/Analytics/ChartCard.vue'
import DataTable from '@/components/Analytics/DataTable.vue'
import { openDrill, useAnalytics } from '@/components/Analytics/analytics'
import { FormControl, call } from 'frappe-ui'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const API = 'fcrm_meta_integration.fcrm_meta_integration.marketing_dashboard'
const props = defineProps({ filters: { type: Object, required: true } })
const router = useRouter()

const form = ref('')
const answers = useAnalytics(
  `${API}.get_answers`,
  () => ({ filters: props.filters, form: form.value || undefined }),
  (data) => {
    if (data.form && data.form !== form.value) form.value = data.form
  },
)

const columns = [
  { key: 'label', label: __('Answer'), wrap: true },
  { key: 'leads', label: __('Leads'), format: 'number', align: 'right' },
  { key: 'share', label: __('Share'), format: 'percent', align: 'right', heat: true },
  { key: 'mql_rate', label: __('MQL Rate'), format: 'percent', align: 'right' },
  { key: 'avg_score', label: __('Avg. Score'), format: 'percent', align: 'right' },
]

function questionSubtitle(q) {
  let text = __('Answered by {0} leads', [q.answered])
  if (q.free_text) text += ' · ' + __('{0} different answers, top 10 shown', [q.distinct])
  return text
}

function drill(q, row, col) {
  if (col.key !== 'leads' && col.key !== 'label') return null
  return async () => {
    const d = await call(`${API}.get_answer_drill`, {
      filters: JSON.stringify(props.filters),
      form: form.value,
      question: q.question,
      answer: row.answer,
    })
    openDrill(d, router)
  }
}
</script>
