<template>
  <div class="flex flex-col gap-2 p-5">
    <FormControl
      v-model="note"
      type="textarea"
      :rows="8"
      :label="__('Reach Note')"
      :placeholder="__('Notes on contacting this lead')"
      :disabled="!editable"
    />
    <div class="flex items-center justify-between gap-3">
      <div class="text-sm text-ink-gray-5">
        {{
          doc.first_reached_on
            ? __('First reached on {0}', [formatDate(doc.first_reached_on)])
            : __('Not reached yet')
        }}
      </div>
      <Button
        v-if="editable"
        variant="solid"
        :label="__('Save')"
        :disabled="note === (doc.reach_note || '')"
        :loading="saving"
        @click="save"
      />
    </div>
  </div>
</template>
<script setup>
// The sales agent's note on contacting a marketing lead. Saved through the API:
// sales users have no write access to the lead itself.
import {
  marketingApi,
  runMarketingAction,
} from '@/components/Marketing/marketing'
import { formatDate } from '@/utils'
import { FormControl } from 'frappe-ui'
import { ref, watch } from 'vue'

const props = defineProps({
  // the Meta Lead
  doc: { type: Object, required: true },
  editable: { type: Boolean, default: false },
})
const emit = defineEmits(['saved'])

const note = ref('')
const saving = ref(false)

watch(
  () => props.doc.reach_note,
  (value) => (note.value = value || ''),
  { immediate: true },
)

async function save() {
  saving.value = true
  const result = await runMarketingAction({
    run: () =>
      marketingApi('save_reach_note', { lead: props.doc.name, note: note.value }),
    success: () => __('Reach Note saved'),
  })
  saving.value = false
  if (result) emit('saved')
}
</script>
