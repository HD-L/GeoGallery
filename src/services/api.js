import axios from 'axios'

// 创建axios实例
const api = axios.create({
  baseURL: '/api',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
api.interceptors.request.use(
  config => {
    // 可以在这里添加token等认证信息
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  response => {
    const res = response.data
    if (!res.success) {
      // 统一错误处理
      console.error('API Error:', res.message)
      return Promise.reject(new Error(res.message || 'Error'))
    }
    return res.data
  },
  error => {
    console.error('Request Error:', error)
    return Promise.reject(error)
  }
)

// API接口定义
export default {
  // 媒体文件相关接口
  async getMediaFiles(params = {}) {
    return api.get('/media/files', { params })
  },
  
  async getAlbums() {
    return api.get('/media/albums')
  },
  
  async getAlbumFiles(albumId) {
    return api.get(`/media/albums/${albumId}/files`)
  },
  
  async getLocations() {
    return api.get('/media/locations')
  },
  
  // 任务相关接口
  async createScanTask(data) {
    return api.post('/tasks/scan', data)
  },
  
  async createBurstTask(data) {
    return api.post('/tasks/burst', data)
  },
  
  async getTasks(params = {}) {
    return api.get('/tasks', { params })
  },
  
  async getTaskProgress(taskId) {
    return api.get(`/tasks/${taskId}/progress`)
  },
  
  // 配置相关接口
  async getFolderRules() {
    return api.get('/config/folder-rules')
  },
  
  async updateFolderRules(rules) {
    return api.post('/config/folder-rules', { rules })
  },
  
  // 删除文件夹
  async deleteAlbum(albumId) {
    return api.delete(`/media/albums/${albumId}`)
  },
  
  // 删除文件
  async deleteMediaFile(fileId) {
    return api.delete(`/media/files/${fileId}`)
  }
}