<template>
  <div class="flex flex-col gap-2">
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
        :disabled="note === savedNote"
        :loading="saving"
        @click="save"
      />
    </div>
  </div>
</template>
<script>
import { reactive } from 'vue'

// Unsaved notes by lead. Not component state: switching tabs changes the URL, which
// remounts the page, and a note typed during a call must survive that.
const drafts = reactive({})
</script>
<script setup>
// The sales agent's note on contacting a marketing lead. Saved through the API:
// sales users have no write access to the lead itself.
import {
  marketingApi,
  runMarketingAction,
} from '@/components/Marketing/marketing'
import { formatDate } from '@/utils'
import { FormControl } from 'frappe-ui'
import { computed, ref, watch } from 'vue'

const props = defineProps({
  // the Marketing Lead
  doc: { type: Object, required: true },
  editable: { type: Boolean, default: false },
})
const emit = defineEmits(['saved'])

const saving = ref(false)

const savedNote = computed(() => props.doc.reach_note || '')
const note = computed({
  get: () => drafts[props.doc.name] ?? savedNote.value,
  set: (value) => {
    drafts[props.doc.name] = value
    dropSavedDraft()
  },
})

function dropSavedDraft() {
  if (drafts[props.doc.name] === savedNote.value) delete drafts[props.doc.name]
}
// the saved note arrives when the lead is reloaded
watch(savedNote, dropSavedDraft)

async function save() {
  const submitted = note.value
  saving.value = true
  const result = await runMarketingAction({
    run: () =>
      marketingApi('save_reach_note', { lead: props.doc.name, note: submitted }),
    success: () => __('Reach Note saved'),
  })
  saving.value = false
  if (!result) return
  // the server trims the note; keep what was typed while saving
  if (note.value === submitted) note.value = result.reach_note
  emit('saved')
}
</script>
