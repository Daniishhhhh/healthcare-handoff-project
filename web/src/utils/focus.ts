// Where keyboard and screen-reader focus goes when the control that had it is
// disabled or gone. Otherwise it drops to the page body and the place is lost.

const HOMES = 'li, section, main'

const lost = () => !document.activeElement || document.activeElement === document.body

export function focusHeading(container: Element | null | undefined) {
  if (!container) return
  const target = container.querySelector<HTMLElement>('h1, h2, h3') ?? (container as HTMLElement)
  if (!target.hasAttribute('tabindex')) target.tabIndex = -1
  target.focus()
}

/**
 * Call before an action. The returned function, called once the page has been
 * redrawn, puts focus back on the same control, or failing that on the heading of
 * the nearest part of the page that is still there. It moves nothing if focus is
 * already somewhere, such as on an error.
 */
export function rememberFocus(): () => void {
  const from = document.activeElement as HTMLElement | null
  const homes: Element[] = []
  for (let home = from?.parentElement?.closest(HOMES); home; home = home.parentElement?.closest(HOMES)) {
    homes.push(home)
  }
  return () => {
    if (!lost()) return
    if (from?.isConnected && !from.matches(':disabled')) from.focus()
    if (lost()) focusHeading(homes.find((h) => h.isConnected) ?? document.querySelector('main'))
  }
}
