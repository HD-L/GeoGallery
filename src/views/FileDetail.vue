<template>
  <div class="file-detail-container">
    <el-card v-loading="loading" class="detail-card">
      <template #header>
        <div class="card-header">
          <span>文件详情</span>
          <el-button type="primary" @click="goBack">
            <el-icon><ArrowLeft /></el-icon>
            返回
          </el-button>
        </div>
      </template>
      
      <div v-if="fileInfo" class="file-detail-content">
        <!-- 文件预览 -->
        <div class="file-preview">
          <img
            v-if="!isVideo"
            :src="getFileUrl()"
            :alt="fileInfo.filename"
            class="preview-image"
          />
          <video
            v-else
            :src="getFileUrl()"
            controls
            class="preview-video"
          >
            您的浏览器不支持视频播放
          </video>
        </div>
        
        <!-- 文件信息 -->
        <div class="file-info">
          <h2>{{ fileInfo.filename }}</h2>
          
          <el-descriptions :column="1" border>
            <el-descriptions-item label="文件路径">
              {{ fileInfo.filepath }}
            </el-descriptions-item>
            <el-descriptions-item label="文件大小">
              {{ formatFileSize(fileInfo.filesize) }}
            </el-descriptions-item>
            <el-descriptions-item label="文件类型">
              {{ fileInfo.filetype.toUpperCase() }}
            </el-descriptions-item>
            <el-descriptions-item label="创建时间">
              {{ formatDateTime(fileInfo.create_time) }}
            </el-descriptions-item>
            <el-descriptions-item label="修改时间">
              {{ formatDateTime(fileInfo.modify_time) }}
            </el-descriptions-item>
            <el-descriptions-item label="拍摄时间">
              {{ fileInfo.capture_time ? formatDateTime(fileInfo.capture_time) : '未知' }}
            </el-descriptions-item>
            <el-descriptions-item label="位置信息" v-if="fileInfo.latitude && fileInfo.longitude">
              <div class="location-info">
                <p>{{ fileInfo.location_name || '未知位置' }}</p>
                <p>坐标：{{ fileInfo.latitude.toFixed(6) }}, {{ fileInfo.longitude.toFixed(6) }}</p>
                <el-button type="primary" size="small" @click="showLocationOnMap">
                  <el-icon><Location /></el-icon>
                  在地图上查看
                </el-button>
              </div>
            </el-descriptions-item>
            <el-descriptions-item label="连拍信息" v-if="fileInfo.is_burst">
              <div class="burst-info">
                <p>属于连拍组 #{{ fileInfo.burst_group_id }}</p>
                <el-button type="primary" size="small" @click="viewBurstGroup">
                  <el-icon><Picture /></el-icon>
                  查看连拍组
                </el-button>
              </div>
            </el-descriptions-item>
            <el-descriptions-item label="所属相册" v-if="fileInfo.album_id">
              {{ albumInfo?.name || '未知相册' }}
            </el-descriptions-item>
          </el-descriptions>
          
          <!-- 操作按钮 -->
          <div class="action-buttons">
            <el-button type="primary" @click="downloadFile">
              <el-icon><Download /></el-icon>
              下载文件
            </el-button>
            <el-button @click="shareFile">
              <el-icon><Share /></el-icon>
              分享文件
            </el-button>
            <el-button type="danger" @click="deleteFile">
              <el-icon><Delete /></el-icon>
              删除文件
            </el-button>
          </div>
        </div>
      </div>
      
      <div v-else class="empty">
        <el-empty description="文件不存在或已被删除" />
      </div>
    </el-card>
    
    <!-- 相关文件 -->
    <el-card class="related-files-card" v-if="relatedFiles.length > 0">
      <template #header>
        <div class="card-header">
          <span>相关文件</span>
        </div>
      </template>
      
      <div class="related-files">
        <div
          v-for="file in relatedFiles"
          :key="file.id"
          class="related-file-item"
          @click="viewRelatedFile(file.id)"
        >
          <div class="related-file-thumbnail">
            <img :src="getThumbnailUrl(file)" :alt="file.filename" loading="lazy" />
            <div v-if="isVideoFile(file)" class="video-badge">
              <el-icon class="video-icon"><VideoPlay /></el-icon>
            </div>
          </div>
          <div class="related-file-name">{{ truncateFilename(file.filename) }}</div>
        </div>
      </div>
    </el-card>
    
    <!-- 确认删除对话框 -->
    <el-dialog
      v-model="confirmDeleteVisible"
      title="确认删除"
      width="30%"
    >
      <p>确定要删除文件 "{{ fileInfo?.filename }}" 吗？</p>
      <p class="warning-text">此操作不可撤销</p>
      <template #footer>
        <el-button @click="confirmDeleteVisible = false">取消</el-button>
        <el-button type="danger" @click="confirmDelete">确定删除</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Location, Picture, Download, Share, Delete, VideoPlay } from '@element-plus/icons-vue'
import api from '../services/api.js'

export default {
  name: 'FileDetail',
  components: {
    ArrowLeft,
    Location,
    Picture,
    Download,
    Share,
    Delete,
    VideoPlay
  },
  setup() {
    const route = useRoute()
    const router = useRouter()
    
    // 状态管理
    const loading = ref(false)
    const fileInfo = ref(null)
    const albumInfo = ref(null)
    const relatedFiles = ref([])
    const confirmDeleteVisible = ref(false)
    
    // 计算属性
    const isVideo = computed(() => {
      if (!fileInfo.value) return false
      const videoTypes = ['mp4', 'mov', 'avi', 'mkv', 'wmv']
      return videoTypes.includes(fileInfo.value.filetype.toLowerCase())
    })
    
    // 加载文件详情
    const loadFileDetail = async () => {
      const fileId = route.params.id
      if (!fileId) return
      
      loading.value = true
      try {
        // 获取文件详情（这里简化处理，实际应该调用专门的API）
        const files = await api.getMediaFiles()
        const file = files.find(f => f.id === parseInt(fileId))
        
        if (file) {
          fileInfo.value = file
          
          // 加载相关信息
          await loadRelatedInfo(file)
          await loadRelatedFiles(file)
        }
      } catch (error) {
        console.error('Failed to load file detail:', error)
      } finally {
        loading.value = false
      }
    }
    
    // 加载相关信息
    const loadRelatedInfo = async (file) => {
      try {
        // 加载相册信息
        if (file.album_id) {
          const albums = await api.getAlbums()
          albumInfo.value = albums.find(a => a.id === file.album_id)
        }
      } catch (error) {
        console.error('Failed to load related info:', error)
      }
    }
    
    // 加载相关文件
    const loadRelatedFiles = async (file) => {
      try {
        const files = await api.getMediaFiles()
        
        // 查找同一时间相近的文件
        const timeRange = 3600000 // 1小时内
        const related = files.filter(f => {
          if (f.id === file.id) return false
          if (!f.capture_time || !file.capture_time) return false
          
          const fileTime = new Date(file.capture_time).getTime()
          const relatedTime = new Date(f.capture_time).getTime()
          
          return Math.abs(relatedTime - fileTime) <= timeRange
        }).slice(0, 12) // 最多显示12个相关文件
        
        relatedFiles.value = related
      } catch (error) {
        console.error('Failed to load related files:', error)
      }
    }
    
    // 返回上一页
    const goBack = () => {
      router.back()
    }
    
    // 获取文件URL
    const getFileUrl = () => {
      if (!fileInfo.value) return ''
      return fileInfo.value.filepath
    }
    
    // 获取缩略图URL
    const getThumbnailUrl = (file) => {
      // 实际应该返回缩略图URL
      return file.filepath
    }
    
    // 判断是否为视频文件
    const isVideoFile = (file) => {
      const videoTypes = ['mp4', 'mov', 'avi', 'mkv', 'wmv']
      return videoTypes.includes(file.filetype.toLowerCase())
    }
    
    // 格式化文件名
    const truncateFilename = (filename, maxLength = 12) => {
      if (filename.length <= maxLength) return filename
      return filename.substring(0, maxLength) + '...'
    }
    
    // 格式化文件大小
    const formatFileSize = (bytes) => {
      if (bytes === 0) return '0 Bytes'
      const k = 1024
      const sizes = ['Bytes', 'KB', 'MB', 'GB']
      const i = Math.floor(Math.log(bytes) / Math.log(k))
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
    }
    
    // 格式化日期时间
    const formatDateTime = (datetimeStr) => {
      if (!datetimeStr) return ''
      const date = new Date(datetimeStr)
      return date.toLocaleString('zh-CN')
    }
    
    // 在地图上显示位置
    const showLocationOnMap = () => {
      if (fileInfo.value.latitude && fileInfo.value.longitude) {
        router.push({
          path: '/map',
          query: {
            lat: fileInfo.value.latitude,
            lng: fileInfo.value.longitude,
            zoom: 15
          }
        })
      }
    }
    
    // 查看连拍组
    const viewBurstGroup = () => {
      // 跳转到连拍组查看页面
      console.log('查看连拍组:', fileInfo.value.burst_group_id)
    }
    
    // 下载文件
    const downloadFile = () => {
      const link = document.createElement('a')
      link.href = getFileUrl()
      link.download = fileInfo.value.filename
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
    }
    
    // 分享文件
    const shareFile = () => {
      // 实现分享功能
      console.log('分享文件:', fileInfo.value.id)
    }
    
    // 删除文件
    const deleteFile = () => {
      confirmDeleteVisible.value = true
    }
    
    // 确认删除
    const confirmDelete = async () => {
      try {
        // 实现删除逻辑
        console.log('删除文件:', fileInfo.value.id)
        
        // 关闭对话框并返回
        confirmDeleteVisible.value = false
        router.back()
      } catch (error) {
        console.error('Failed to delete file:', error)
      }
    }
    
    // 查看相关文件
    const viewRelatedFile = (fileId) => {
      router.push(`/file/${fileId}`)
    }
    
    // 监听路由变化
    onMounted(() => {
      loadFileDetail()
    })
    
    return {
      loading,
      fileInfo,
      albumInfo,
      relatedFiles,
      isVideo,
      confirmDeleteVisible,
      goBack,
      getFileUrl,
      getThumbnailUrl,
      isVideoFile,
      truncateFilename,
      formatFileSize,
      formatDateTime,
      showLocationOnMap,
      viewBurstGroup,
      downloadFile,
      shareFile,
      deleteFile,
      confirmDelete,
      viewRelatedFile
    }
  }
}
</script>

<style scoped>
.file-detail-container {
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.detail-card {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.file-detail-content {
  display: flex;
  gap: 30px;
  height: calc(100% - 60px);
  overflow: hidden;
}

/* 文件预览样式 */
.file-preview {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #f5f7fa;
  border-radius: 8px;
  overflow: hidden;
  min-width: 400px;
}

.preview-image,
.preview-video {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

/* 文件信息样式 */
.file-info {
  width: 400px;
  overflow-y: auto;
}

.file-info h2 {
  margin-bottom: 20px;
  color: #303133;
  font-size: 20px;
}

.location-info p,
.burst-info p {
  margin: 5px 0;
  color: #606266;
}

.action-buttons {
  margin-top: 30px;
  display: flex;
  gap: 10px;
}

.warning-text {
  color: #f56c6c;
  font-weight: 500;
}

/* 相关文件样式 */
.related-files-card {
  flex-shrink: 0;
}

.related-files {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 15px;
  padding: 10px 0;
}

.related-file-item {
  cursor: pointer;
  transition: transform 0.2s;
  text-align: center;
}

.related-file-item:hover {
  transform: translateY(-4px);
}

.related-file-thumbnail {
  position: relative;
  width: 100%;
  height: 100px;
  border-radius: 6px;
  overflow: hidden;
  margin-bottom: 8px;
}

.related-file-thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.video-badge {
  position: absolute;
  bottom: 4px;
  right: 4px;
  background-color: rgba(0, 0, 0, 0.6);
  padding: 2px 6px;
  border-radius: 3px;
}

.video-icon {
  color: #fff;
  font-size: 12px;
}

.related-file-name {
  font-size: 12px;
  color: #606266;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 300px;
}

/* 响应式设计 */
@media screen and (max-width: 768px) {
  .file-detail-content {
    flex-direction: column;
  }
  
  .file-preview {
    min-width: auto;
    height: 300px;
  }
  
  .file-info {
    width: 100%;
  }
  
  .related-files {
    grid-template-columns: repeat(auto-fill, minmax(80px, 1fr));
    gap: 10px;
  }
  
  .related-file-thumbnail {
    height: 80px;
  }
}
</style>