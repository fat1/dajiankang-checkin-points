import { onBeforeUnmount, ref } from 'vue'

/** 是否为窄屏（<768px），随窗口变化更新。 */
export function useIsMobile() {
  const media = window.matchMedia('(max-width: 767px)')
  const isMobile = ref(media.matches)
  const update = (event) => {
    isMobile.value = event.matches
  }
  media.addEventListener('change', update)
  onBeforeUnmount(() => media.removeEventListener('change', update))
  return isMobile
}
