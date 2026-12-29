<template>
  <Dialog
    v-model="show"
    :options="{ title: __('Convert to Organization'), size: '5xl' }"
    :disableOutsideClickToClose="true"
  >
    <template #body-content>
      <div class="grid gap-6 md:grid-cols-5">
        <div class="md:col-span-2 md:max-h-[65vh] md:overflow-y-auto">
          <div class="mb-1 text-base font-medium text-ink-gray-9">
            {{ __('Lead Answers') }}
          </div>
          <div class="mb-2 text-sm text-ink-gray-5">
            {{ __('Click an answer to copy it') }}
          </div>
          <button
            v-for="(row, i) in answers"
            :key="i"
            type="button"
            class="group flex w-full items-start justify-between gap-2 rounded px-2 py-1.5 text-start hover:bg-surface-gray-2"
            @click="copyToClipboard(String(row.answer))"
          >
            <span class="min-w-0">
              <span dir="auto" class="block text-left text-sm text-ink-gray-5">{{ row.question }}</span>
              <span dir="auto" class="block text-left break-words text-base text-ink-gray-9">
                {{ row.answer }}
              </span>
            </span>
            <FeatherIcon
              name="copy"
              class="mt-1 h-3.5 w-3.5 shrink-0 text-ink-gray-4 group-hover:text-ink-gray-7"
            />
          </button>
        </div>

        <div
          v-if="defaults.data"
          class="flex flex-col gap-6 md:col-span-3 md:max-h-[65vh] md:overflow-y-auto md:px-1"
        >
          <section v-for="section in sections" :key="section.key">
            <div class="mb-3 text-base font-medium text-ink-gray-9">
              {{ section.label }}
            </div>
            <div class="grid gap-4 sm:grid-cols-2">
              <component
                :is="field.link ? Link : FormControl"
                v-for="field in section.fields"
                :key="field.name"
                v-model="form[section.key][field.name]"
                :class="{ 'sm:col-span-2': field.wide }"
                :label="field.label"
                :doctype="field.link"
                :type="field.link ? undefined : field.type || 'text'"
                :required="field.required"
              />
            </div>
          </section>
        </div>
        <div v-else class="text-base text-ink-gray-5 md:col-span-3">
          {{ defaults.error ? errorMessage(defaults.error) : __('Loading...') }}
        </div>
      </div>
    </template>
    <template #actions>
      <div class="flex items-center justify-end gap-3">
        <div v-if="question" class="text-base text-ink-gray-7">
          {{ question.text }}
        </div>
        <Button
          variant="solid"
          :label="question?.confirm || __('Create Organization')"
          :disabled="!form.organization.organization_name?.trim()"
          :loading="saving"
          @click="convert"
        />
      </div>
    </template>
  </Dialog>
</template>
<script setup>
// Converts a marketing lead to an organization with its contact person. The form starts
// with what the answers tell; the answers stay beside it, to copy the rest from.
import Link from '@/components/Controls/Link.vue'
import {
  errorMessage,
  marketingApi,
  runMarketingAction,
} from '@/components/Marketing/marketing'
import { copyToClipboard } from '@/utils'
import { Button, Dialog, FeatherIcon, FormControl, createResource } from 'frappe-ui'
import { computed, reactive, ref, watch } from 'vue'

const props = defineProps({
  lead: { type: String, required: true },
  // [{ question, answer }]
  answers: { type: Array, default: () => [] },
})
const emit = defineEmits(['converted'])
const show = defineModel({ type: Boolean })

const sections = [
  {
    key: 'organization',
    label: __('Organization'),
    fields: [
      {
        name: 'organization_name',
        label: __('Organization Name'),
        required: true,
        wide: true,
      },
      { name: 'custom_country', label: __('Country'), link: 'Country' },
      {
        name: 'custom_account_type',
        label: __('Account Type'),
        link: 'Lead Account Type',
      },
      { name: 'custom_category', label: __('Category') },
      { name: 'custom_education_stages', label: __('Education Stages') },
      {
        name: 'custom_number_of_students',
        label: __('Number of Students'),
        type: 'number',
      },
      { name: 'custom_phone_numbers', label: __('Phone Numbers') },
      { name: 'website', label: __('Website') },
      {
        name: 'custom_description',
        label: __('Description'),
        type: 'textarea',
        wide: true,
      },
    ],
  },
  {
    key: 'contact',
    label: __('Contact Person'),
    fields: [
      { name: 'full_name', label: __('Full Name') },
      { name: 'job_title', label: __('Job Title') },
      { name: 'phone', label: __('Phone') },
      { name: 'email', label: __('Email') },
    ],
  },
]

const form = reactive({ organization: {}, contact: {} })
const saving = ref(false)
// name of an organization that has the entered name
const existing = ref('')
// { full_name, organization } of a contact with the entered phone, in another organization
const contactOfOther = ref(null)

// what the agent has to confirm before the conversion goes on
const question = computed(() => {
  if (contactOfOther.value) {
    const { full_name, organization } = contactOfOther.value
    return {
      text: __(
        'This phone belongs to {0} of organization {1}. Move the contact to {2}, or change the phone.',
        [full_name, organization, form.organization.organization_name],
      ),
      confirm: __('Move Contact'),
    }
  }
  if (existing.value) {
    return {
      text: __(
        'Organization {0} already exists. Link the lead to it, or change the name.',
        [existing.value],
      ),
      confirm: __('Link to Existing'),
    }
  }
  return null
})

const defaults = createResource({
  url: 'fcrm_meta_integration.fcrm_meta_integration.portal.get_conversion_defaults',
  params: { lead: props.lead },
  auto: true,
  onSuccess: (data) => Object.assign(form, structuredClone(data)),
})

watch(
  () => form.organization.organization_name,
  () => {
    existing.value = ''
    contactOfOther.value = null
  },
)
watch(
  () => form.contact.phone,
  () => (contactOfOther.value = null),
)

async function convert() {
  saving.value = true
  const result = await runMarketingAction({
    run: () =>
      marketingApi('convert_to_organization', {
        lead: props.lead,
        organization: form.organization,
        contact: form.contact,
        link_existing: existing.value ? 1 : 0,
        move_contact: contactOfOther.value ? 1 : 0,
      }),
    success: ({ organization }) =>
      organization && __('Linked to {0}', [organization]),
  })
  saving.value = false
  if (!result) return
  if (result.existing) {
    existing.value = result.existing
    return
  }
  if (result.contact_of_other) {
    contactOfOther.value = result.contact_of_other
    return
  }
  show.value = false
  emit('converted')
}
</script>
