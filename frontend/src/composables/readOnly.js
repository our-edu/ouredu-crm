// Read-only mode of a document page (e.g. leads / deals for the marketing team):
// the page provides it, the panels and activities inside inject it to hide their
// editing actions. The server enforces it too.
import { computed, inject, provide, unref } from 'vue'

const KEY = 'crmReadOnly'

export function provideReadOnly(value) {
  provide(
    KEY,
    computed(() => Boolean(unref(value))),
  )
}

export function useReadOnly() {
  return inject(
    KEY,
    computed(() => false),
  )
}
