<template>
  <SideField :label="__('Sales Agent')">
    <Link
      v-if="editable"
      doctype="Sales Agent"
      :value="doc.sales_agent || ''"
      @change="change"
    >
      <!-- the picker itself knows only the names of the options it has loaded -->
      <template #target="{ togglePopover }">
        <Button
          class="w-full !justify-between"
          :label="agentName || doc.sales_agent || __('Select an agent')"
          iconRight="chevron-down"
          :loading="saving"
          @click="togglePopover()"
        />
      </template>
    </Link>
    <template v-else>{{ agentName || doc.sales_agent || '-' }}</template>
  </SideField>
</template>
<script setup>
// The sales agent of a marketing lead. Managers can give the lead to another one,
// through the API: they have no write access to the lead itself.
import Link from '@/components/Controls/Link.vue'
import SideField from '@/components/Marketing/SideField.vue'
import {
  marketingApi,
  runMarketingAction,
} from '@/components/Marketing/marketing'
import { Button } from 'frappe-ui'
import { ref } from 'vue'

const props = defineProps({
  // the Marketing Lead
  doc: { type: Object, required: true },
  agentName: { type: String, default: '' },
  editable: { type: Boolean, default: false },
})
const emit = defineEmits(['changed'])

const saving = ref(false)

async function change(sales_agent) {
  if (sales_agent === (props.doc.sales_agent || '')) return
  saving.value = true
  const result = await runMarketingAction({
    run: () =>
      marketingApi('set_sales_agent', { lead: props.doc.name, sales_agent }),
    success: () => __('Sales Agent updated'),
  })
  saving.value = false
  if (result) emit('changed')
}
</script>
