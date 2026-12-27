import { usersStore } from '@/stores/users'
import { dayjs, createListResource } from 'frappe-ui'
import { computed, ref, watch } from 'vue'
import { allTimeSlots } from '@/components/Calendar/utils'

export const showEventModal = ref(false)
export const activeEvent = ref(null)

export function useEvent({
  doctype,
  docname,
  filters = null,
  participants = true,
  notifications = true,
}) {
  const { getUser } = usersStore()

  if (!filters) {
    if (doctype && docname) {
      filters = {
        reference_doctype: doctype,
        reference_docname: docname,
      }
    } else {
      filters = {}
    }
  }

  const eventsResource = createListResource({
    doctype: 'Event',
    // Also picks up Events only linked via their "links" Dynamic Link
    // table (not just a matching reference_doctype/reference_docname) -
    // insert/setValue/delete below still go through the normal
    // doctype-based frappe.client.* methods regardless of this override,
    // only the list-fetch itself is replaced.
    url: 'ouredu_fcrm_customizations.api.event.get_events',
    cache: ['calendar-events', docname],
    fields: [
      'name',
      'status',
      'subject',
      'description',
      'starts_on',
      'ends_on',
      'all_day',
      'event_type',
      'event_category',
      'custom_event_status',
      'custom_comment',
      'location',
      'color',
      'attending',
      'owner',
      'reference_doctype',
      'reference_docname',
      'creation',
    ],
    filters: filters,
    auto: true,
    limit: 50,
    orderBy: 'creation desc',
  })

  const eventParticipantsResource = createListResource({
    doctype: 'Event Participants',
    fields: ['*'],
    parent: 'Event',
  })

  const eventNotificationsResource = createListResource({
    doctype: 'Event Notifications',
    fields: ['*'],
    parent: 'Event',
  })

  // Fetch child rows from a watcher, never from the computed below: an empty
  // result would otherwise re-trigger the computed and refetch forever.
  function loadChildRows(resource, parentfield) {
    const eventNames = (eventsResource.data || []).map((e) => e.name)
    if (!eventNames.length) return
    resource.update({
      filters: { parenttype: 'Event', parentfield, parent: ['in', eventNames] },
      pageLength: 9999,
    })
    resource.reload()
  }

  watch(
    [() => eventsResource.data, () => eventsResource.setValue.data],
    () => {
      if (participants)
        loadChildRows(eventParticipantsResource, 'event_participants')
      if (notifications)
        loadChildRows(eventNotificationsResource, 'notifications')
    },
    { immediate: true },
  )

  const events = computed(() => {
    if (!eventsResource.data) return []
    const participantRows = eventParticipantsResource.data || []
    const notificationRows = eventNotificationsResource.data || []

    eventsResource.data.forEach((event) => {
      if (participants) {
        if (typeof event.owner !== 'object') {
          event.owner = {
            label: getUser(event.owner).full_name,
            image: getUser(event.owner).user_image,
            name: event.owner,
          }
        }
        event.event_participants = participantRows.filter(
          (participant) => participant.parent === event.name,
        )
        event.participants = [
          event.owner,
          ...event.event_participants.map((participant) => ({
            label: getUser(participant.email).full_name || participant.email,
            image: getUser(participant.email).user_image || '',
            name: participant.email,
          })),
        ]
      }
      if (notifications) {
        event.notifications = notificationRows.filter(
          (notification) => notification.parent === event.name,
        )
      }
    })

    return eventsResource.data
  })

  const startEndTime = (
    startTime,
    endTime,
    isFullDay = false,
    format = 'h:mm a',
  ) => {
    const start = dayjs(startTime)
    const end = dayjs(endTime)

    if (isFullDay) return __('All Day')

    return `${start.format(format)} - ${end.format(format)}`
  }

  const startDate = (startTime, format = 'ddd, D MMM YYYY') => {
    const start = dayjs(startTime)
    return start.format(format)
  }

  return {
    eventsResource,
    eventParticipantsResource,
    events,
    startEndTime,
    startDate,
  }
}

export function normalizeParticipants(list = []) {
  const seen = new Set()
  const out = []
  for (const a of list || []) {
    if (!a?.email || seen.has(a.email)) continue
    seen.add(a.email)
    out.push({
      email: a.email,
      reference_doctype: a.reference_doctype || 'Contact',
      reference_docname: a.reference_docname || '',
    })
  }
  return out
}

export function formatDuration(mins) {
  if (mins < 60) return __('{0} mins', [mins])
  let hours = mins / 60
  if (hours % 1 !== 0 && hours % 1 !== 0.5) {
    hours = hours.toFixed(2)
  }
  if (Number.isInteger(hours)) {
    return hours === 1 ? __('1 hr') : __('{0} hrs', [hours])
  }
  return `${hours} hrs`
}

export function buildEndTimeOptions(fromTime) {
  const timeSlots = allTimeSlots()
  if (!fromTime) return timeSlots
  const startIndex = timeSlots.findIndex((o) => o.value > fromTime)
  if (startIndex === -1) return []
  const [fh, fm] = fromTime.split(':').map((n) => parseInt(n))
  const fromTotal = fh * 60 + fm
  return timeSlots.slice(startIndex).map((o) => {
    const [th, tm] = o.value.split(':').map((n) => parseInt(n))
    const toTotal = th * 60 + tm
    const duration = toTotal - fromTotal
    return { ...o, label: `${o.label} (${formatDuration(duration)})` }
  })
}

export function computeAutoToTime(fromTime) {
  if (!fromTime) return ''
  const [hour, minute] = fromTime.split(':').map((n) => parseInt(n))
  let nh = hour + 1
  let nm = minute
  if (nh >= 24) {
    nh = 23
    nm = 59
  }
  return `${String(nh).padStart(2, '0')}:${String(nm).padStart(2, '0')}`
}

export function validateTimeRange({ fromDate, fromTime, toTime, isFullDay }) {
  if (isFullDay) return { valid: true, error: null }
  if (!fromTime || !toTime) {
    return { valid: false, error: __('Start & End Time Are Required') }
  }
  const start = dayjs(fromDate + ' ' + fromTime)
  const end = dayjs(fromDate + ' ' + toTime)
  if (!start.isValid() || !end.isValid()) {
    return { valid: false, error: __('Invalid Start Or End Time') }
  }
  if (end.diff(start, 'minute') <= 0) {
    return { valid: false, error: __('End Time Should Be After Start Time') }
  }
  return { valid: true, error: null }
}

export function parseEventDoc(doc) {
  if (!doc) return {}
  const { getUser } = usersStore()

  return {
    id: doc.name,
    title: doc.subject,
    description: doc.description,
    status: doc.status,
    fromDate: dayjs(doc.starts_on).format('YYYY-MM-DD'),
    toDate: dayjs(doc.ends_on).format('YYYY-MM-DD'),
    fromTime: dayjs(doc.starts_on).format('HH:mm'),
    toTime: dayjs(doc.ends_on).format('HH:mm'),
    isFullDay: doc.all_day,
    eventType: doc.event_type,
    location: doc.location || '',
    color: doc.color,
    attending: doc.attending,
    referenceDoctype: doc.reference_doctype,
    referenceDocname: doc.reference_docname,
    event_participants: doc.event_participants || [],
    notifications: doc.notifications || [],
    owner: doc.owner
      ? {
          label: getUser(doc.owner).full_name,
          image: getUser(doc.owner).user_image,
          value: doc.owner,
        }
      : null,
  }
}
