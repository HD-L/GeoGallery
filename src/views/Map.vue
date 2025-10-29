<template>
  <div class="map-container">
    <!-- 地图控制栏 -->
    <div class="map-controls">
      <el-input
        v-model="searchLocation"
        placeholder="搜索位置"
        prefix-icon="el-icon-search"
        style="width: 300px;"
        @keyup.enter="performSearchLocation"
      />
      <el-select v-model="markerCluster" placeholder="标记样式" style="width: 150px; margin-left: 10px;">
        <el-option label="聚类显示" value="cluster" />
        <el-option label="单独标记" value="single" />
      </el-select>
      <el-button type="primary" @click="refreshMap" style="margin-left: 10px;">刷新地图</el-button>
    </div>
    
    <!-- 主地图区域 -->
    <div class="map-content">
      <div ref="mapContainer" style="height: 100%; width: 100%;"></div>
    </div>
    
    <!-- 侧边栏 - 显示选中位置的媒体文件 -->
    <div class="map-sidebar" :class="{ 'show': showSidebar }">
      <div class="sidebar-header">
        <h3>{{ selectedLocation?.location_name || '位置详情' }}</h3>
        <el-button type="text" @click="showSidebar = false" class="close-btn">
          <el-icon><Close /></el-icon>
        </el-button>
      </div>
      
      <div class="location-info" v-if="selectedLocation">
        <p><strong>坐标：</strong>{{ selectedLocation.latitude.toFixed(6) }}, {{ selectedLocation.longitude.toFixed(6) }}</p>
        <p><strong>文件数量：</strong>{{ selectedLocation.count }}</p>
        <p v-if="selectedLocation.latest_file">
          <strong>最新文件：</strong>{{ selectedLocation.latest_file.filename }}
        </p>
      </div>
      
      <div class="location-files">
        <h4>文件列表</h4>
        <div v-if="selectedLocation?.files && selectedLocation.files.length > 0" class="file-list">
          <div
            v-for="file in selectedLocation.files"
            :key="file.id"
            class="file-item"
            @click="viewMediaFile(file.id)"
          >
            <div class="file-thumbnail">
              <img :src="getThumbnailUrl(file.id)" :alt="file.filename" loading="lazy" />
            </div>
            <div class="file-info">
              <div class="file-name">{{ file.filename }}</div>
              <div class="file-time">{{ formatDateTime(file.capture_time) }}</div>
            </div>
          </div>
        </div>
        <div v-else class="empty-files">暂无文件</div>
      </div>
    </div>
    
    <!-- 文件预览对话框 -->
    <el-dialog
      v-model="previewVisible"
      :title="previewFile?.filename"
      width="90%"
      center
      @close="closePreview"
    >
      <div v-if="previewFile" class="media-preview">
        <img
          v-if="!isVideoFile(previewFile)"
          :src="getFullFileUrl(previewFile)"
          :alt="previewFile.filename"
          class="preview-image"
        />
        <video
          v-else
          :src="getFullFileUrl(previewFile)"
          controls
          class="preview-video"
        >
          您的浏览器不支持视频播放
        </video>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { Close } from '@element-plus/icons-vue'
import api from '../services/api.js'

export default {
  name: 'Map',
  components: {
    Close
  },
  setup() {
    // 状态管理
    const mapContainer = ref(null)
    let mapInstance = null
    const loading = ref(false)
    const locations = ref([])
    const markers = ref([])
    const markerGroups = ref({})
    const searchLocation = ref('')
    const markerCluster = ref('cluster')
    const showSidebar = ref(false)
    const selectedLocation = ref(null)
    
    // 预览状态
    const previewVisible = ref(false)
    const previewFile = ref(null)
    
    // 初始化地图
    const initMap = () => {
      if (!mapContainer.value) return
      
      // 创建地图实例
      mapInstance = L.map(mapContainer.value, {
        center: [39.9042, 116.4074], // 北京坐标作为默认中心点
        zoom: 5,
        zoomControl: true,
        attributionControl: true
      })
      
      // 添加底图图层
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors',
        maxZoom: 19
      }).addTo(mapInstance)
      
      // 加载位置数据
      loadLocations()
    }
    
    // 加载位置数据
    const loadLocations = async () => {
      loading.value = true
      try {
        const data = await api.getLocations()
        locations.value = data
        updateMarkers(data)
      } catch (error) {
        console.error('Failed to load locations:', error)
      } finally {
        loading.value = false
      }
    }
    
    // 更新标记
    const updateMarkers = (locationData) => {
      if (!mapInstance) return
      
      // 清除现有标记
      clearMarkers()
      
      if (markerCluster.value === 'cluster') {
        // 简化的聚类实现（按位置分组）
        const locationGroups = {}
        
        locationData.forEach(location => {
          if (location.latitude && location.longitude) {
            const key = `${location.latitude.toFixed(4)},${location.longitude.toFixed(4)}`
            if (!locationGroups[key]) {
              locationGroups[key] = []
            }
            locationGroups[key].push(location)
          }
        })
        
        // 添加聚类标记
        Object.entries(locationGroups).forEach(([key, locationsInGroup]) => {
          const [lat, lng] = key.split(',').map(Number)
          const totalCount = locationsInGroup.reduce((sum, loc) => sum + (loc.count || 0), 0)
          const firstLocation = locationsInGroup[0]
          
          const marker = L.marker([lat, lng])
          
          // 设置聚类弹出信息
          const popupContent = `
            <div class="map-popup">
              <h4>${firstLocation.location_name || '未知位置'}</h4>
              <p>文件数量: ${totalCount}</p>
              <p>聚合位置数: ${locationsInGroup.length}</p>
              <button class="view-details" data-id="${key}">查看详情</button>
            </div>
          `
          marker.bindPopup(popupContent)
          
          // 添加点击事件
          marker.on('click', () => {
            // 使用第一个位置作为代表性位置
            selectLocation(firstLocation)
          })
          
          marker.addTo(mapInstance)
          markers.value.push(marker)
        })
      } else {
        // 单独标记模式
        locationData.forEach(location => {
          if (location.latitude && location.longitude) {
            // 创建标记
            const marker = L.marker([location.latitude, location.longitude])
            
            // 设置弹出信息
            const popupContent = `
              <div class="map-popup">
                <h4>${location.location_name || '未知位置'}</h4>
                <p>文件数量: ${location.count}</p>
                <button class="view-details" data-id="${location.latitude},${location.longitude}">查看详情</button>
              </div>
            `
            marker.bindPopup(popupContent)
            
            // 添加点击事件
            marker.on('click', () => {
              selectLocation(location)
            })
            
            marker.addTo(mapInstance)
            markers.value.push(marker)
          }
        })
      }
      
      // 调整地图视野以显示所有标记
      if (markers.value.length > 0) {
        const bounds = L.latLngBounds(markers.value.map(m => m.getLatLng()))
        mapInstance.fitBounds(bounds, { padding: [50, 50] })
      }
      
      // 为弹出窗口中的按钮添加事件监听
      setTimeout(() => {
        document.querySelectorAll('.view-details').forEach(btn => {
          btn.addEventListener('click', (e) => {
            e.preventDefault()
            const id = e.target.getAttribute('data-id')
            const [lat, lng] = id.split(',').map(Number)
            const location = locationData.find(l => 
              Math.abs(l.latitude - lat) < 0.000001 && 
              Math.abs(l.longitude - lng) < 0.000001
            )
            if (location) {
              selectLocation(location)
            }
          })
        })
      }, 100)
    }
    
    // 清除所有标记
    const clearMarkers = () => {
      markers.value.forEach(marker => {
        mapInstance.removeLayer(marker)
      })
      markers.value = []
    }
    
    // 选择位置
    const selectLocation = (location) => {
      selectedLocation.value = location
      showSidebar.value = true
      
      // 移动地图到选中位置
      if (mapInstance) {
        mapInstance.panTo([location.latitude, location.longitude], {
          animate: true,
          duration: 1
        })
      }
    }
    
    // 搜索位置
    const performSearchLocation = async () => {
      if (!searchLocation.value) return
      
      // 这里应该调用地理编码API
      // 简化处理：在现有位置中查找
      const foundLocation = locations.value.find(loc => 
        loc.location_name && loc.location_name.includes(searchLocation.value)
      )
      
      if (foundLocation) {
        selectLocation(foundLocation)
      } else {
        // 提示未找到
        console.log('未找到该位置')
      }
    }
    
    // 刷新地图
    const refreshMap = () => {
      loadLocations()
    }
    
    // 查看媒体文件
    const viewMediaFile = async (fileId) => {
      try {
        // 获取文件详情（这里简化处理，实际应该调用API）
        // 从当前选中位置的文件列表中查找
        const file = selectedLocation.value.files.find(f => f.id === fileId)
        if (file) {
          previewFile.value = file
          previewVisible.value = true
        }
      } catch (error) {
        console.error('Failed to view media file:', error)
      }
    }
    
    // 关闭预览
    const closePreview = () => {
      previewFile.value = null
      previewVisible.value = false
    }
    
    // 获取缩略图URL
    const getThumbnailUrl = (fileId) => {
      // 实际应该返回缩略图URL
      // 这里简化处理
      return `/thumbnail/${fileId}`
    }
    
    // 获取完整文件URL
    const getFullFileUrl = (file) => {
      // 实际应该返回完整文件URL
      return `/files/${file.id}`
    }
    
    // 判断是否为视频文件
    const isVideoFile = (file) => {
      const videoExtensions = ['mp4', 'mov', 'avi', 'mkv', 'wmv']
      const ext = file.filename.split('.').pop().toLowerCase()
      return videoExtensions.includes(ext)
    }
    
    // 格式化日期时间
    const formatDateTime = (datetimeStr) => {
      if (!datetimeStr) return ''
      const date = new Date(datetimeStr)
      return date.toLocaleString('zh-CN')
    }
    
    // 生命周期钩子
    onMounted(async () => {
      await nextTick()
      initMap()
      
      // 监听刷新事件
      window.addEventListener('refresh-data', refreshMap)
    })
    
    onUnmounted(() => {
      if (mapInstance) {
        mapInstance.remove()
        mapInstance = null
      }
      window.removeEventListener('refresh-data', refreshMap)
    })
    
    return {
      mapContainer,
      performSearchLocation,
      markerCluster,
      showSidebar,
      selectedLocation,
      previewVisible,
      previewFile,
      searchLocation,
      refreshMap,
      viewMediaFile,
      closePreview,
      getThumbnailUrl,
      getFullFileUrl,
      isVideoFile,
      formatDateTime
    }
  }
}
</script>

<style scoped>
.map-container {
  height: 100%;
  display: flex;
  flex-direction: column;
}

/* 地图控制栏样式 */
.map-controls {
  display: flex;
  align-items: center;
  padding: 15px;
  background-color: #fff;
  border-radius: 8px;
  margin-bottom: 10px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
}

/* 地图内容样式 */
.map-content {
  flex: 1;
  position: relative;
  border-radius: 8px;
  overflow: hidden;
}

#map {
  width: 100%;
  height: 100%;
  z-index: 1;
}

/* 侧边栏样式 */
.map-sidebar {
  position: absolute;
  right: 0;
  top: 0;
  bottom: 0;
  width: 350px;
  background-color: #fff;
  box-shadow: -2px 0 8px rgba(0, 0, 0, 0.15);
  z-index: 10;
  display: flex;
  flex-direction: column;
  transform: translateX(100%);
  transition: transform 0.3s ease;
}

.map-sidebar.show {
  transform: translateX(0);
}

.sidebar-header {
  padding: 20px;
  border-bottom: 1px solid #f0f0f0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.sidebar-header h3 {
  margin: 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.close-btn {
  color: #909399;
}

.close-btn:hover {
  color: #606266;
}

.location-info {
  padding: 15px 20px;
  border-bottom: 1px solid #f0f0f0;
  background-color: #fafafa;
}

.location-info p {
  margin: 5px 0;
  color: #606266;
  font-size: 14px;
}

.location-files {
  flex: 1;
  overflow-y: auto;
  padding: 15px;
}

.location-files h4 {
  margin-bottom: 15px;
  color: #303133;
  font-size: 14px;
  font-weight: 600;
}

.file-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.file-item {
  display: flex;
  align-items: center;
  padding: 10px;
  background-color: #fafafa;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.2s;
}

.file-item:hover {
  background-color: #f0f0f0;
}

.file-thumbnail {
  width: 60px;
  height: 60px;
  border-radius: 4px;
  overflow: hidden;
  margin-right: 12px;
}

.file-thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.file-info {
  flex: 1;
  min-width: 0;
}

.file-name {
  font-size: 14px;
  color: #303133;
  margin-bottom: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.file-time {
  font-size: 12px;
  color: #909399;
}

.empty-files {
  text-align: center;
  color: #909399;
  padding: 20px;
}

/* 预览样式 */
.media-preview {
  padding: 10px;
}

.preview-image,
.preview-video {
  max-width: 100%;
  max-height: 70vh;
  display: block;
  margin: 0 auto;
}

/* 地图弹出窗口样式 */
:deep(.map-popup) {
  font-size: 14px;
}

:deep(.map-popup h4) {
  margin: 0 0 8px 0;
  color: #303133;
}

:deep(.map-popup p) {
  margin: 4px 0;
  color: #606266;
}

:deep(.view-details) {
  margin-top: 8px;
  padding: 4px 12px;
  background-color: #409EFF;
  color: #fff;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
}

:deep(.view-details:hover) {
  background-color: #66b1ff;
}

/* 响应式设计 */
@media screen and (max-width: 768px) {
  .map-controls {
    flex-direction: column;
    align-items: stretch;
    gap: 10px;
  }
  
  .map-controls > * {
    width: 100% !important;
    margin-left: 0 !important;
  }
  
  .map-sidebar {
    width: 100%;
  }
}
</style>