<template>
  <div class="timeline-container">
    <!-- 筛选器 -->
    <div class="filter-bar">
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        range-separator="至"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        @change="handleDateRangeChange"
        style="width: 300px;"
      />
      <el-select v-model="fileTypeFilter" placeholder="文件类型" clearable style="width: 120px; margin-left: 10px;">
        <el-option label="全部" value="" />
        <el-option label="图片" value="image" />
        <el-option label="视频" value="video" />
      </el-select>
      <el-button type="primary" @click="applyFilters" style="margin-left: 10px;">筛选</el-button>
    </div>
    
    <!-- 时间轴内容 -->
    <div class="timeline-content">
      <div v-if="loading" class="loading">
        <el-skeleton :rows="5" animated />
      </div>
      
      <div v-else-if="mediaGroups.length === 0" class="empty">
        <el-empty description="暂无媒体文件" />
      </div>
      
      <div v-else class="media-groups">
        <div v-for="group in mediaGroups" :key="group.date" class="media-group">
          <h2 class="date-header">{{ formatDate(group.date) }}</h2>
          <div class="media-grid">
            <div
              v-for="media in group.media"
              :key="media.id"
              class="media-item"
              @click="viewMedia(media)"
            >
              <div class="media-thumbnail">
                <img :src="getThumbnailUrl(media)" :alt="media.filename" loading="lazy" />
                <div v-if="isVideo(media)" class="video-overlay">
                  <el-icon class="video-icon"><VideoPlay /></el-icon>
                </div>
              </div>
              <div class="media-info">
                <div class="media-filename">{{ truncateFilename(media.filename) }}</div>
                <div class="media-time">{{ formatTime(media.capture_time) }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 文件预览对话框 -->
    <el-dialog
      v-model="previewVisible"
      :title="currentMedia?.filename"
      width="90%"
      center
      @close="closePreview"
    >
      <div v-if="currentMedia" class="media-preview">
        <img
          v-if="!isVideo(currentMedia)"
          :src="getFullSizeUrl(currentMedia)"
          :alt="currentMedia.filename"
          class="preview-image"
        />
        <video
          v-else
          :src="getFullSizeUrl(currentMedia)"
          controls
          class="preview-video"
        >
          您的浏览器不支持视频播放
        </video>
        
        <div class="media-details">
          <h3>{{ currentMedia.filename }}</h3>
          <p>文件大小：{{ formatFileSize(currentMedia.filesize) }}</p>
          <p>拍摄时间：{{ formatDateTime(currentMedia.capture_time) }}</p>
          <p v-if="currentMedia.location_name">位置：{{ currentMedia.location_name }}</p>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { VideoPlay } from '@element-plus/icons-vue'
import api from '../services/api.js'

export default {
  name: 'TimeLine',
  components: {
    VideoPlay
  },
  setup() {
    const router = useRouter()
    
    // 状态管理
    const loading = ref(false)
    const mediaFiles = ref([])
    const mediaGroups = ref([])
    const dateRange = ref([])
    const fileTypeFilter = ref('')
    
    // 预览状态
    const previewVisible = ref(false)
    const currentMedia = ref(null)
    
    // 加载媒体文件
    const loadMediaFiles = async () => {
      loading.value = true
      try {
        const params = {}
        if (dateRange.value.length === 2) {
          params.start_date = dateRange.value[0]
          params.end_date = dateRange.value[1]
        }
        
        const files = await api.getMediaFiles(params)
        mediaFiles.value = files
        
        // 按日期分组
        groupMediaByDate(files)
      } catch (error) {
        console.error('Failed to load media files:', error)
      } finally {
        loading.value = false
      }
    }
    
    // 按日期分组媒体文件
    const groupMediaByDate = (files) => {
      const groups = {}
      
      files.forEach(file => {
        if (file.capture_time) {
          const date = new Date(file.capture_time).toISOString().split('T')[0]
          if (!groups[date]) {
            groups[date] = []
          }
          groups[date].push(file)
        }
      })
      
      // 转换为数组并排序
      mediaGroups.value = Object.keys(groups)
        .sort((a, b) => new Date(b) - new Date(a))
        .map(date => ({
          date,
          media: groups[date]
        }))
    }
    
    // 处理日期范围变化
    const handleDateRangeChange = () => {
      // 可以在这里添加防抖逻辑
    }
    
    // 应用筛选器
    const applyFilters = () => {
      // 应用筛选逻辑
      let filtered = [...mediaFiles.value]
      
      // 文件类型筛选
      if (fileTypeFilter.value) {
        const imageTypes = ['jpg', 'jpeg', 'png', 'gif']
        const videoTypes = ['mp4', 'mov', 'avi']
        
        if (fileTypeFilter.value === 'image') {
          filtered = filtered.filter(file => imageTypes.includes(file.filetype.toLowerCase()))
        } else if (fileTypeFilter.value === 'video') {
          filtered = filtered.filter(file => videoTypes.includes(file.filetype.toLowerCase()))
        }
      }
      
      // 重新分组
      groupMediaByDate(filtered)
    }
    
    // 查看媒体文件
    const viewMedia = (media) => {
      currentMedia.value = media
      previewVisible.value = true
    }
    
    // 关闭预览
    const closePreview = () => {
      currentMedia.value = null
      previewVisible.value = false
    }
    
    // 获取缩略图URL（这里简化处理，实际应该有缩略图服务）
    const getThumbnailUrl = (media) => {
      // 实际应该返回缩略图URL
      // 这里为了演示，直接返回文件路径
      return media.filepath
    }
    
    // 获取完整大小URL
    const getFullSizeUrl = (media) => {
      return media.filepath
    }
    
    // 判断是否为视频
    const isVideo = (media) => {
      const videoTypes = ['mp4', 'mov', 'avi', 'mkv', 'wmv']
      return videoTypes.includes(media.filetype.toLowerCase())
    }
    
    // 格式化日期
    const formatDate = (dateStr) => {
      const date = new Date(dateStr)
      const now = new Date()
      const yesterday = new Date(now)
      yesterday.setDate(yesterday.getDate() - 1)
      
      if (date.toDateString() === now.toDateString()) {
        return '今天'
      } else if (date.toDateString() === yesterday.toDateString()) {
        return '昨天'
      } else {
        return `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日`
      }
    }
    
    // 格式化时间
    const formatTime = (timeStr) => {
      if (!timeStr) return ''
      const date = new Date(timeStr)
      return `${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`
    }
    
    // 格式化日期时间
    const formatDateTime = (datetimeStr) => {
      if (!datetimeStr) return ''
      const date = new Date(datetimeStr)
      return date.toLocaleString('zh-CN')
    }
    
    // 格式化文件大小
    const formatFileSize = (bytes) => {
      if (bytes === 0) return '0 Bytes'
      const k = 1024
      const sizes = ['Bytes', 'KB', 'MB', 'GB']
      const i = Math.floor(Math.log(bytes) / Math.log(k))
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
    }
    
    // 截断文件名
    const truncateFilename = (filename, maxLength = 15) => {
      if (filename.length <= maxLength) return filename
      return filename.substring(0, maxLength) + '...'
    }
    
    // 监听刷新事件
    watch(() => window.addEventListener('refresh-data', loadMediaFiles))
    
    onMounted(() => {
      loadMediaFiles()
    })
    
    return {
      loading,
      mediaGroups,
      dateRange,
      fileTypeFilter,
      previewVisible,
      currentMedia,
      handleDateRangeChange,
      applyFilters,
      viewMedia,
      closePreview,
      getThumbnailUrl,
      getFullSizeUrl,
      isVideo,
      formatDate,
      formatTime,
      formatDateTime,
      formatFileSize,
      truncateFilename
    }
  }
}
</script>

<style scoped>
.timeline-container {
  height: 100%;
}

.filter-bar {
  display: flex;
  align-items: center;
  margin-bottom: 20px;
  padding: 15px;
  background-color: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
}

.timeline-content {
  height: calc(100% - 80px);
  overflow-y: auto;
}

.loading {
  padding: 20px;
}

.empty {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.media-groups {
  display: flex;
  flex-direction: column;
  gap: 30px;
}

.media-group {
  background-color: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
}

.date-header {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 2px solid #f0f0f0;
}

.media-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 15px;
}

.media-item {
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  border-radius: 8px;
  overflow: hidden;
  background-color: #fafafa;
}

.media-item:hover {
  transform: translateY(-4px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.media-thumbnail {
  position: relative;
  width: 100%;
  height: 150px;
  overflow: hidden;
}

.media-thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s;
}

.media-item:hover .media-thumbnail img {
  transform: scale(1.05);
}

.video-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.2);
  display: flex;
  align-items: center;
  justify-content: center;
}

.video-icon {
  font-size: 32px;
  color: #fff;
}

.media-info {
  padding: 10px;
}

.media-filename {
  font-size: 14px;
  color: #606266;
  margin-bottom: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.media-time {
  font-size: 12px;
  color: #909399;
}

/* 预览样式 */
.media-preview {
  padding: 10px;
}

.preview-image,
.preview-video {
  max-width: 100%;
  max-height: 60vh;
  display: block;
  margin: 0 auto 20px;
}

.media-details {
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.media-details h3 {
  margin-bottom: 10px;
  color: #303133;
}

.media-details p {
  margin: 5px 0;
  color: #606266;
}

/* 响应式设计 */
@media screen and (max-width: 768px) {
  .filter-bar {
    flex-direction: column;
    align-items: stretch;
    gap: 10px;
  }
  
  .filter-bar > * {
    width: 100% !important;
    margin-left: 0 !important;
  }
  
  .media-grid {
    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    gap: 10px;
  }
  
  .media-thumbnail {
    height: 100px;
  }
}
</style>