<template>
  <div class="flex flex-col gap-4">
    <MetricTableCard
      dataset="marketing"
      :filters="filters"
      group-by="form"
      :metrics="['leads', 'evaluated', 'mql', 'not_mql', 'mql_rate', 'avg_score', 'evaluated_rate']"
      share-of="leads"
      :heat="['leads', 'mql_rate']"
      openable
      :title="__('Lead Forms')"
      :subtitle="__('Click a form to open it')"
      @open="(row) => openRoute({ name: 'Marketing Form', params: { formId: row.key } }, router)"
    />
    <div class="grid grid-cols-1 gap-4 lg:grid-cols-3">
      <BreakdownCard
        dataset="marketing"
        :filters="evaluatedOnly"
        metric="leads"
        group-by="score_band"
        chart="vbar"
        :title="__('Score Distribution')"
        :subtitle="__('Evaluated leads per score band')"
      />
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="mql_rate"
        group-by="template"
        :title="__('MQL Rate by Template')"
        :subtitle="__('MQL / evaluated leads')"
      />
      <BreakdownCard
        dataset="marketing"
        :filters="filters"
        metric="avg_score"
        group-by="form"
        :top="10"
        :title="__('Avg. Score by Form')"
        :subtitle="__('Of the evaluated leads')"
      />
    </div>
    <AnswersCard :filters="filters" />
  </div>
</template>
<script setup>
// Forms & Quality tab: per-form volume and quality, score distribution, and how
// leads answered the forms' questions.
import AnswersCard from './AnswersCard.vue'
import BreakdownCard from '@/components/Analytics/BreakdownCard.vue'
import MetricTableCard from '@/components/Analytics/MetricTableCard.vue'
import { openRoute } from '@/components/Analytics/analytics'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  filters: { type: Object, required: true },
  compare: { type: Boolean, default: false },
})
const router = useRouter()

// the score bands of the evaluated leads only (unless a quality is already chosen)
const evaluatedOnly = computed(() =>
  props.filters.quality?.length ? props.filters : { ...props.filters, quality: ['mql', 'not_mql'] },
)
</script>
