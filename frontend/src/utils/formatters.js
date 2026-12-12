export function money(value) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(Number(value))
}

export function eventDate(value, options = { month: 'short', day: 'numeric' }) {
  return new Intl.DateTimeFormat('en-IN', options).format(new Date(value))
}
