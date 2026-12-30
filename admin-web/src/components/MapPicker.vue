<script setup>
// 地图选点：点击地图或拖动标记设置经纬度，并实时画出签到半径圆。
// 瓦片使用高德（GCJ-02），与后端坐标系一致，无需坐标转换。
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const props = defineProps({
  latitude: { type: Number, default: null },
  longitude: { type: Number, default: null },
  radius: { type: Number, default: 100 },
  height: { type: String, default: '420px' },
})
const emit = defineEmits(['update:latitude', 'update:longitude'])

const TILE_URL = 'https://wprd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=7&x={x}&y={y}&z={z}'
const CHINA_CENTER = [35.0, 105.0]
const PRIMARY = '#12A594'

const el = ref(null)
let map = null
let marker = null
let circle = null
let observer = null

// 用 CSS 画标记，避免 Leaflet 默认图标在打包后路径失效
const pinIcon = L.divIcon({
  className: 'map-pin',
  html: '<span class="map-pin__dot"></span>',
  iconSize: [28, 28],
  iconAnchor: [14, 28],
})

function hasPosition() {
  return Number.isFinite(props.latitude) && Number.isFinite(props.longitude)
}

function emitPosition(latlng) {
  emit('update:latitude', Number(latlng.lat.toFixed(6)))
  emit('update:longitude', Number(latlng.lng.toFixed(6)))
}

/** 根据 props 同步标记与半径圆；recenter 为 true 时把视野移到标记处。 */
function render(recenter) {
  if (!map) return
  if (!hasPosition()) {
    marker?.remove()
    circle?.remove()
    marker = circle = null
    return
  }
  const position = [props.latitude, props.longitude]
  const radius = Math.max(Number(props.radius) || 0, 1)
  if (!marker) {
    marker = L.marker(position, { draggable: true, icon: pinIcon }).addTo(map)
    marker.on('drag', () => circle?.setLatLng(marker.getLatLng()))
    marker.on('dragend', () => emitPosition(marker.getLatLng()))
    circle = L.circle(position, {
      radius,
      color: PRIMARY,
      weight: 2,
      fillColor: PRIMARY,
      fillOpacity: 0.15,
    }).addTo(map)
  } else {
    marker.setLatLng(position)
    circle.setLatLng(position)
    circle.setRadius(radius)
  }
  if (recenter) map.setView(position, Math.max(map.getZoom(), 16))
  else if (!map.getBounds().contains(position)) map.panTo(position)
}

onMounted(() => {
  map = L.map(el.value, {
    center: hasPosition() ? [props.latitude, props.longitude] : CHINA_CENTER,
    zoom: hasPosition() ? 16 : 4,
    minZoom: 3,
    maxZoom: 18,
  })
  map.attributionControl.setPrefix(false)
  L.tileLayer(TILE_URL, { subdomains: '1234', maxZoom: 18, attribution: '&copy; 高德地图' }).addTo(map)
  map.on('click', (event) => emitPosition(event.latlng))
  render(false)

  // 容器在抽屉动画结束或窗口变化后尺寸会变，需要通知 Leaflet 重新计算
  observer = new ResizeObserver(() => map?.invalidateSize())
  observer.observe(el.value)
})

// 首次获得坐标（如编辑时数据到达）需要居中，其余只移动标记
watch(
  () => [props.latitude, props.longitude],
  (_, previous) => render(!Number.isFinite(previous?.[0]) || !Number.isFinite(previous?.[1])),
)
watch(
  () => props.radius,
  () => render(false),
)

onBeforeUnmount(() => {
  observer?.disconnect()
  map?.remove()
  map = marker = circle = null
})
</script>

<template>
  <div class="map-picker">
    <div ref="el" class="map-picker__map" :style="{ height }" />
    <p class="map-picker__tip">点击地图或拖动标记设置门店位置，绿色圆圈为签到有效范围（坐标系 GCJ-02）。</p>
  </div>
</template>

<style scoped>
.map-picker__map {
  width: 100%;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-card);
  overflow: hidden;
  z-index: 0;
}

.map-picker__tip {
  margin: 8px 0 0;
  font-size: 12px;
  color: var(--c-text-2);
}

.map-picker :deep(.map-pin) {
  background: none;
  border: none;
}

.map-picker :deep(.map-pin__dot) {
  display: block;
  width: 28px;
  height: 28px;
  background: var(--c-primary);
  border: 3px solid #fff;
  border-radius: 50% 50% 50% 0;
  transform: rotate(-45deg) scale(0.8);
  transform-origin: center;
  box-shadow: 0 2px 8px rgba(18, 38, 63, 0.35);
}
</style>
