<template>
  <div class="album-container">
    <div class="album-layout">
      <!-- 左侧文件夹树 -->
      <div class="folder-tree">
        <h3>文件夹</h3>
        <el-tree
          v-loading="loadingTree"
          :data="albumTree"
          :props="defaultProps"
          :expand-on-click-node="false"
          node-key="id"
          @node-click="handleNodeClick"
          @node-expand="handleNodeExpand"
          @node-contextmenu="handleNodeContextMenu"
        >
          <template #default="{ node, data }">
            <span class="folder-node">
              <el-icon v-if="data.children && data.children.length > 0"><Folder /></el-icon>
              <el-icon v-else><Document /></el-icon>
              <span class="folder-name">{{ data.name }}</span>
              <span class="file-count">({{ data.file_count || 0 }})</span>
            </span>
          </template>
        </el-tree>
      </div>
      
      <!-- 右侧文件列表 -->
      <div class="file-list">
        <!-- 面包屑导航 -->
        <el-breadcrumb separator="/" style="margin-bottom: 20px;">
          <el-breadcrumb-item
            v-for="(crumb, index) in breadcrumbs"
            :key="index"
            @click="navigateToCrumb(crumb)"
            :class="{ 'clickable': index < breadcrumbs.length - 1 }"
          >
            {{ crumb.name }}
          </el-breadcrumb-item>
        </el-breadcrumb>
        
        <!-- 当前文件夹信息 -->
        <div class="folder-info">
          <h2>{{ currentFolder.name || '全部文件' }}</h2>
          <p>共 {{ currentFiles.length }} 个文件</p>
        </div>
        
        <!-- 文件网格 -->
        <div v-if="loadingFiles" class="loading">
          <el-skeleton :rows="12" animated />
        </div>
        
        <div v-else-if="currentFiles.length === 0" class="empty">
          <el-empty description="当前文件夹为空" />
        </div>
        
        <div v-else class="files-grid">
          <div
            v-for="file in currentFiles"
            :key="file.id"
            class="file-item"
            @click="viewFile(file)"
            @contextmenu="handleFileContextMenu($event, file)"
          >
            <div class="file-thumbnail">
              <img :src="getThumbnailUrl(file)" :alt="file.filename" loading="lazy" />
              <div v-if="isVideo(file)" class="video-badge">
                <el-icon class="video-icon"><VideoPlay /></el-icon>
              </div>
            </div>
            <div class="file-info">
              <div class="file-name">{{ truncateName(file.filename) }}</div>
              <div class="file-meta">
                <span class="file-size">{{ formatFileSize(file.filesize) }}</span>
                <span class="file-date">{{ formatDate(file.capture_time) }}</span>
              </div>
            </div>
          </div>
        </div>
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
      <div v-if="previewFile" class="file-preview">
        <img
          v-if="!isVideo(previewFile)"
          :src="getFileUrl(previewFile)"
          :alt="previewFile.filename"
          class="preview-image"
        />
        <video
          v-else
          :src="getFileUrl(previewFile)"
          controls
          class="preview-video"
        >
          您的浏览器不支持视频播放
        </video>
      </div>
    </el-dialog>
    
    <!-- 右键菜单 -->
    <el-dropdown
      v-model:visible="contextMenuVisible"
      :show-timeout="0"
      :hide-timeout="0"
      trigger="manual"
      :dropdown-menu-attributes="{ 'style': `left: ${contextMenuPosition.x}px; top: ${contextMenuPosition.y}px;` }"
    >
      <el-dropdown-menu>
        <el-dropdown-item @click="handleDelete">{{ contextMenuType === 'folder' ? '删除文件夹' : '删除文件' }}</el-dropdown-item>
      </el-dropdown-menu>
    </el-dropdown>
    
    <!-- 确认对话框 -->
    <el-dialog v-model="confirmDialogVisible" title="确认删除" width="400px">
      <p>{{ confirmDialogMessage }}</p>
      <template #footer>
        <el-button @click="confirmDialogVisible = false">取消</el-button>
        <el-button type="danger" @click="confirmDelete">确认删除</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { Folder, Document, VideoPlay } from '@element-plus/icons-vue'
import api from '../services/api.js'

export default {
  name: 'Album',
  components: {
    Folder,
    Document,
    VideoPlay
  },
  setup() {
    // 状态管理
    const loadingTree = ref(false)
    const loadingFiles = ref(false)
    const albums = ref([])
    const albumTree = ref([])
    const currentFolder = ref({})
    const currentFiles = ref([])
    const breadcrumbs = ref([{ id: null, name: '全部文件' }])
    
    // 预览状态
    const previewVisible = ref(false)
    const previewFile = ref(null)
    
    // 右键菜单状态
    const contextMenuVisible = ref(false)
    const contextMenuPosition = ref({ x: 0, y: 0 })
    const contextMenuType = ref('') // 'folder' 或 'file'
    const contextMenuData = ref(null) // 当前操作的数据项
    
    // 确认对话框状态
    const confirmDialogVisible = ref(false)
    const confirmDialogMessage = ref('')
    
    // 树形图配置
    const defaultProps = {
      children: 'children',
      label: 'name'
    }
    
    // 加载相册数据
    const loadAlbums = async () => {
      loadingTree.value = true
      try {
        const data = await api.getAlbums()
        albums.value = data
        albumTree.value = buildAlbumTree(data)
      } catch (error) {
        console.error('Failed to load albums:', error)
      } finally {
        loadingTree.value = false
      }
    }
    
    // 构建相册树
    const buildAlbumTree = (albums) => {
      const map = {}
      const roots = []
      
      // 先创建所有节点的映射
      albums.forEach(album => {
        map[album.id] = { ...album, children: [] }
      })
      
      // 构建树结构
      albums.forEach(album => {
        if (album.parent_id === null || !map[album.parent_id]) {
          roots.push(map[album.id])
        } else {
          map[album.parent_id].children.push(map[album.id])
        }
      })
      
      return roots
    }
    
    // 加载文件夹文件
    const loadFolderFiles = async (albumId) => {
      loadingFiles.value = true
      try {
        let files = []
        if (albumId) {
          files = await api.getAlbumFiles(albumId)
        } else {
          // 获取所有文件
          files = await api.getMediaFiles()
        }
        currentFiles.value = files
      } catch (error) {
        console.error('Failed to load folder files:', error)
      } finally {
        loadingFiles.value = false
      }
    }
    
    // 处理节点点击
    const handleNodeClick = (data) => {
      currentFolder.value = data
      loadFolderFiles(data.id)
      updateBreadcrumbs(data)
    }
    
    // 处理节点展开
    const handleNodeExpand = (data) => {
      // 可以在这里实现懒加载子节点
    }
    
    // 处理文件夹右键菜单
    const handleNodeContextMenu = (event, data, node, tree) => {
      event.preventDefault()
      event.stopPropagation()
      
      contextMenuType.value = 'folder'
      contextMenuData.value = data
      contextMenuPosition.value = {
        x: event.clientX,
        y: event.clientY
      }
      contextMenuVisible.value = true
    }
    
    // 处理文件右键菜单
    const handleFileContextMenu = (event, file) => {
      event.preventDefault()
      event.stopPropagation()
      
      contextMenuType.value = 'file'
      contextMenuData.value = file
      contextMenuPosition.value = {
        x: event.clientX,
        y: event.clientY
      }
      contextMenuVisible.value = true
    }
    
    // 处理删除操作
    const handleDelete = () => {
      contextMenuVisible.value = false
      
      if (contextMenuType.value === 'folder') {
        confirmDialogMessage.value = `确定要删除文件夹 "${contextMenuData.value.name}" 吗？此操作将同时删除该文件夹下的所有文件。`
      } else {
        confirmDialogMessage.value = `确定要删除文件 "${contextMenuData.value.filename}" 吗？`
      }
      
      confirmDialogVisible.value = true
    }
    
    // 确认删除
    const confirmDelete = async () => {
      try {
        if (contextMenuType.value === 'folder') {
          await api.deleteAlbum(contextMenuData.value.id)
          // 重新加载相册数据
          await loadAlbums()
          // 如果正在查看被删除的文件夹，返回根目录
          if (currentFolder.value.id === contextMenuData.value.id) {
            currentFolder.value = { name: '全部文件' }
            loadFolderFiles(null)
            breadcrumbs.value = [{ id: null, name: '全部文件' }]
          } else {
            // 否则重新加载当前文件夹的文件
            loadFolderFiles(currentFolder.value.id || null)
          }
        } else {
          await api.deleteMediaFile(contextMenuData.value.id)
          // 从当前文件列表中移除
          currentFiles.value = currentFiles.value.filter(file => file.id !== contextMenuData.value.id)
        }
        
        // 显示成功消息（这里可以使用Element Plus的Message组件）
        console.log('删除成功')
      } catch (error) {
        console.error('删除失败:', error)
      } finally {
        confirmDialogVisible.value = false
      }
    }
    
    // 更新面包屑
    const updateBreadcrumbs = (node) => {
      const path = []
      let current = node
      
      // 向上遍历，构建路径
      while (current) {
        path.unshift({ id: current.id, name: current.name })
        // 查找父节点
        current = findParentNode(current.parent_id)
      }
      
      // 添加根节点
      path.unshift({ id: null, name: '全部文件' })
      breadcrumbs.value = path
    }
    
    // 查找父节点
    const findParentNode = (parentId) => {
      if (!parentId) return null
      
      // 递归查找父节点
      const findNode = (nodes) => {
        for (const node of nodes) {
          if (node.id === parentId) return node
          if (node.children && node.children.length > 0) {
            const found = findNode(node.children)
            if (found) return found
          }
        }
        return null
      }
      
      return findNode(albumTree.value)
    }
    
    // 导航到面包屑节点
    const navigateToCrumb = (crumb) => {
      if (crumb.id === null) {
        // 根节点
        currentFolder.value = { name: '全部文件' }
        loadFolderFiles(null)
        breadcrumbs.value = [crumb]
      } else {
        // 查找完整的节点数据
        const findNodeData = (nodes) => {
          for (const node of nodes) {
            if (node.id === crumb.id) return node
            if (node.children) {
              const found = findNodeData(node.children)
              if (found) return found
            }
          }
          return null
        }
        
        const nodeData = findNodeData(albumTree.value)
        if (nodeData) {
          handleNodeClick(nodeData)
        }
      }
    }
    
    // 查看文件
    const viewFile = (file) => {
      previewFile.value = file
      previewVisible.value = true
    }
    
    // 关闭预览
    const closePreview = () => {
      previewFile.value = null
      previewVisible.value = false
    }
    
    // 获取缩略图URL
    const getThumbnailUrl = (file) => {
      // 实际应该返回缩略图URL
      return file.filepath
    }
    
    // 获取文件URL
    const getFileUrl = (file) => {
      return file.filepath
    }
    
    // 判断是否为视频
    const isVideo = (file) => {
      const videoTypes = ['mp4', 'mov', 'avi', 'mkv', 'wmv']
      return videoTypes.includes(file.filetype.toLowerCase())
    }
    
    // 格式化文件名
    const truncateName = (name, maxLength = 15) => {
      if (name.length <= maxLength) return name
      const lastDotIndex = name.lastIndexOf('.')
      if (lastDotIndex > 0) {
        const ext = name.substring(lastDotIndex)
        const base = name.substring(0, lastDotIndex)
        return base.substring(0, maxLength - ext.length - 3) + '...' + ext
      }
      return name.substring(0, maxLength) + '...'
    }
    
    // 格式化文件大小
    const formatFileSize = (bytes) => {
      if (bytes === 0) return '0 Bytes'
      const k = 1024
      const sizes = ['Bytes', 'KB', 'MB', 'GB']
      const i = Math.floor(Math.log(bytes) / Math.log(k))
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
    }
    
    // 格式化日期
    const formatDate = (dateStr) => {
      if (!dateStr) return ''
      const date = new Date(dateStr)
      return date.toLocaleDateString('zh-CN')
    }
    
    // 监听刷新事件和全局点击事件
    onMounted(() => {
      loadAlbums()
      loadFolderFiles(null)
      
      // 点击其他区域关闭右键菜单
      window.addEventListener('click', () => {
        contextMenuVisible.value = false
      })
      
      window.addEventListener('refresh-data', () => {
        loadAlbums()
        loadFolderFiles(currentFolder.value.id || null)
      })
    })
    
    return {
      loadingTree,
      loadingFiles,
      albumTree,
      defaultProps,
      currentFolder,
      currentFiles,
      breadcrumbs,
      previewVisible,
      previewFile,
      contextMenuVisible,
      contextMenuPosition,
      contextMenuType,
      confirmDialogVisible,
      confirmDialogMessage,
      handleNodeClick,
      handleNodeExpand,
      handleNodeContextMenu,
      handleFileContextMenu,
      handleDelete,
      confirmDelete,
      navigateToCrumb,
      viewFile,
      closePreview,
      getThumbnailUrl,
      getFileUrl,
      isVideo,
      truncateName,
      formatFileSize,
      formatDate
    }
  }
}
</script>

<style scoped>
.album-container {
  height: 100%;
}

.album-layout {
  display: flex;
  height: 100%;
  gap: 20px;
}

/* 文件夹树样式 */
.folder-tree {
  width: 300px;
  background-color: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
  overflow-y: auto;
}

.folder-tree h3 {
  margin-bottom: 20px;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.folder-node {
  display: flex;
  align-items: center;
  gap: 8px;
}

.folder-name {
  flex: 1;
}

.file-count {
  font-size: 12px;
  color: #909399;
}

/* 文件列表样式 */
.file-list {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.clickable {
  cursor: pointer;
  color: #409EFF;
}

.folder-info {
  background-color: #fff;
  border-radius: 8px;
  padding: 20px;
  margin-bottom: 20px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
}

.folder-info h2 {
  margin-bottom: 5px;
  color: #303133;
}

.folder-info p {
  color: #909399;
  font-size: 14px;
}

.loading {
  padding: 20px;
}

.empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #fff;
  border-radius: 8px;
}

.files-grid {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 20px;
  overflow-y: auto;
  padding: 10px;
}

.file-item {
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  border-radius: 8px;
  overflow: hidden;
  background-color: #fff;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
}

.file-item:hover {
  transform: translateY(-4px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.file-thumbnail {
  position: relative;
  width: 100%;
  height: 160px;
  overflow: hidden;
}

.file-thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s;
}

.file-item:hover .file-thumbnail img {
  transform: scale(1.05);
}

.video-badge {
  position: absolute;
  bottom: 8px;
  right: 8px;
  background-color: rgba(0, 0, 0, 0.6);
  padding: 4px 8px;
  border-radius: 4px;
  display: flex;
  align-items: center;
}

.video-icon {
  color: #fff;
  font-size: 16px;
}

.file-info {
  padding: 12px;
}

.file-name {
  font-size: 14px;
  color: #303133;
  margin-bottom: 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-weight: 500;
}

.file-meta {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #909399;
}

/* 预览样式 */
.file-preview {
  padding: 10px;
}

.preview-image,
.preview-video {
  max-width: 100%;
  max-height: 70vh;
  display: block;
  margin: 0 auto;
}

/* 响应式设计 */
@media screen and (max-width: 768px) {
  .album-layout {
    flex-direction: column;
  }
  
  .folder-tree {
    width: 100%;
    height: 200px;
  }
  
  .files-grid {
    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    gap: 10px;
  }
  
  .file-thumbnail {
    height: 100px;
  }
}
</style>