import { dayjs } from 'frappe-ui'

export function getLastXDays(range: number = 30): string | null {
  const today = new Date()
  const lastXDate = new Date(today)
  lastXDate.setDate(today.getDate() - range)

  return `${dayjs(lastXDate).format('YYYY-MM-DD')},${dayjs(today).format(
    'YYYY-MM-DD',
  )}`
}

// "from,to" of the current day, week (Saturday to Friday) or month
export function getCurrentPeriod(unit: 'day' | 'week' | 'month'): string {
  const today = dayjs()
  let from = today
  let to = today
  if (unit === 'week') {
    // dayjs: Sunday = 0 ... Saturday = 6; days since the last Saturday
    from = today.subtract((today.day() + 1) % 7, 'day')
    to = from.add(6, 'day')
  } else if (unit === 'month') {
    from = today.startOf('month')
    to = today.endOf('month')
  }
  return `${from.format('YYYY-MM-DD')},${to.format('YYYY-MM-DD')}`
}

export function formatter(range: string) {
  const [from, to] = range.split(',')
  return `${formatRange(from)} to ${formatRange(to)}`
}

export function formatRange(date: string) {
  const dateObj = new Date(date)
  return dateObj.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year:
      dateObj.getFullYear() === new Date().getFullYear()
        ? undefined
        : 'numeric',
  })
}
