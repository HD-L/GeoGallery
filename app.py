from flask import Flask, jsonify, request, send_from_directory, redirect
from flask_cors import CORS
from datetime import datetime
import os
import json
import exifread
# from PIL import Image  # 暂时注释，避免依赖问题
import shutil
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import threading
import time
import re
import subprocess
import sys

# 初始化Flask应用
app = Flask(__name__)
CORS(app)  # 启用跨域支持

# 配置数据库
DATABASE_URL = 'sqlite:///./geogallery.db'
engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 数据库模型
class Config(Base):
    __tablename__ = 'config'
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, index=True)
    value = Column(String)
    description = Column(String)

class MediaFile(Base):
    __tablename__ = 'media_files'
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    filepath = Column(String)
    filesize = Column(Integer)
    filetype = Column(String)
    create_time = Column(DateTime)
    modify_time = Column(DateTime)
    capture_time = Column(DateTime)
    latitude = Column(Float)
    longitude = Column(Float)
    location_name = Column(String)
    album_id = Column(Integer, ForeignKey('albums.id'))
    is_burst = Column(Boolean, default=False)
    burst_group_id = Column(Integer)

class Task(Base):
    __tablename__ = 'tasks'
    id = Column(Integer, primary_key=True, index=True)
    task_type = Column(String)
    status = Column(String)  # pending, running, completed, failed
    progress = Column(Float, default=0.0)
    config_json = Column(String)
    source_path = Column(String)
    target_path = Column(String)
    created_time = Column(DateTime)
    completed_time = Column(DateTime)

class Album(Base):
    __tablename__ = 'albums'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    path = Column(String)
    parent_id = Column(Integer, ForeignKey('albums.id'))
    level = Column(Integer)

# 创建数据库表
Base.metadata.create_all(bind=engine)

# 任务管理
class TaskManager:
    def __init__(self):
        self.tasks = {}
        self.lock = threading.Lock()
    
    def add_task(self, task_id, task_func, *args, **kwargs):
        with self.lock:
            if task_id in self.tasks:
                return False
            
            thread = threading.Thread(target=self._run_task, args=(task_id, task_func, *args), kwargs=kwargs)
            self.tasks[task_id] = {
                'thread': thread,
                'status': 'running'
            }
            thread.daemon = True
            thread.start()
            return True
    
    def _run_task(self, task_id, task_func, *args, **kwargs):
        try:
            task_func(*args, **kwargs)
            with self.lock:
                if task_id in self.tasks:
                    self.tasks[task_id]['status'] = 'completed'
        except Exception as e:
            app.logger.error(f"Task {task_id} failed: {str(e)}")
            with self.lock:
                if task_id in self.tasks:
                    self.tasks[task_id]['status'] = 'failed'
        finally:
            # 任务完成后从内存中移除
            time.sleep(3600)  # 保留1小时后清理
            with self.lock:
                if task_id in self.tasks:
                    del self.tasks[task_id]

# 初始化任务管理器
task_manager = TaskManager()

# 工具函数
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def extract_exif_data(file_path):
    """提取图片的EXIF数据"""
    try:
        with open(file_path, 'rb') as f:
            tags = exifread.process_file(f)
            
            # 提取拍摄时间
            capture_time = None
            if 'EXIF DateTimeOriginal' in tags:
                try:
                    capture_time_str = str(tags['EXIF DateTimeOriginal'])
                    capture_time = datetime.strptime(capture_time_str, '%Y:%m:%d %H:%M:%S')
                except:
                    pass
            
            # 提取GPS信息
            latitude = None
            longitude = None
            location_name = None
            
            # 处理GPS数据
            if 'GPS GPSLatitude' in tags and 'GPS GPSLatitudeRef' in tags and \
               'GPS GPSLongitude' in tags and 'GPS GPSLongitudeRef' in tags:
                try:
                    # 解析纬度
                    lat_dms = tags['GPS GPSLatitude'].values
                    lat_ref = str(tags['GPS GPSLatitudeRef'])
                    lat_deg = float(lat_dms[0].num) / float(lat_dms[0].den)
                    lat_min = float(lat_dms[1].num) / float(lat_dms[1].den)
                    lat_sec = float(lat_dms[2].num) / float(lat_dms[2].den)
                    latitude = lat_deg + (lat_min / 60.0) + (lat_sec / 3600.0)
                    if lat_ref == 'S':
                        latitude = -latitude
                    
                    # 解析经度
                    lon_dms = tags['GPS GPSLongitude'].values
                    lon_ref = str(tags['GPS GPSLongitudeRef'])
                    lon_deg = float(lon_dms[0].num) / float(lon_dms[0].den)
                    lon_min = float(lon_dms[1].num) / float(lon_dms[1].den)
                    lon_sec = float(lon_dms[2].num) / float(lon_dms[2].den)
                    longitude = lon_deg + (lon_min / 60.0) + (lon_sec / 3600.0)
                    if lon_ref == 'W':
                        longitude = -longitude
                    
                except Exception as e:
                    app.logger.error(f"Failed to parse GPS data: {str(e)}")
            
            return {
                'capture_time': capture_time,
                'latitude': latitude,
                'longitude': longitude,
                'location_name': location_name
            }
    except Exception as e:
        app.logger.error(f"Failed to extract EXIF data: {str(e)}")
        return {
            'capture_time': None,
            'latitude': None,
            'longitude': None,
            'location_name': None
        }

def get_file_info(file_path):
    """获取文件基本信息"""
    try:
        stat_info = os.stat(file_path)
        create_time = datetime.fromtimestamp(stat_info.st_ctime)
        modify_time = datetime.fromtimestamp(stat_info.st_mtime)
        filesize = stat_info.st_size
        
        # 获取文件类型
        file_ext = os.path.splitext(file_path)[1].lower()
        filetype = file_ext[1:] if file_ext else 'unknown'
        
        # 尝试提取媒体特定信息
        media_info = extract_exif_data(file_path)
        
        return {
            'filename': os.path.basename(file_path),
            'filepath': file_path,
            'filesize': filesize,
            'filetype': filetype,
            'create_time': create_time,
            'modify_time': modify_time,
            'capture_time': media_info['capture_time'] or create_time,
            'latitude': media_info['latitude'],
            'longitude': media_info['longitude'],
            'location_name': media_info['location_name']
        }
    except Exception as e:
        app.logger.error(f"Failed to get file info: {str(e)}")
        return None

def generate_target_path(file_info, folder_rules):
    """根据规则生成目标路径"""
    try:
        path_parts = []
        
        for rule in folder_rules:
            rule_type = rule.get('type')
            
            if rule_type == 'filetype':
                # 文件类型
                path_parts.append(file_info['filetype'].upper())
            
            elif rule_type == 'location':
                # GPS地点
                if file_info['location_name']:
                    path_parts.append(file_info['location_name'])
                else:
                    path_parts.append('Unknown Location')
            
            elif rule_type in ['year', 'month', 'day', 'hour']:
                # 时间维度
                if file_info['capture_time']:
                    if rule_type == 'year':
                        path_parts.append(f"{file_info['capture_time'].year}年")
                    elif rule_type == 'month':
                        path_parts.append(f"{file_info['capture_time'].month}月")
                    elif rule_type == 'day':
                        path_parts.append(f"{file_info['capture_time'].day}日")
                    elif rule_type == 'hour':
                        path_parts.append(f"{file_info['capture_time'].hour}点")
            
            elif rule_type == 'custom':
                # 自定义文本
                custom_text = rule.get('text', '')
                if custom_text:
                    path_parts.append(custom_text)
        
        return os.path.join(*path_parts)
    except Exception as e:
        app.logger.error(f"Failed to generate target path: {str(e)}")
        return ""

# API路由
@app.route('/api/media/files', methods=['GET'])
def get_media_files():
    """获取媒体文件列表"""
    try:
        db = SessionLocal()
        
        # 获取查询参数
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        query = db.query(MediaFile)
        
        # 时间范围筛选
        if start_date:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            query = query.filter(MediaFile.capture_time >= start_dt)
        
        if end_date:
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')
            # 设置为当天结束时间
            end_dt = end_dt.replace(hour=23, minute=59, second=59)
            query = query.filter(MediaFile.capture_time <= end_dt)
        
        # 按拍摄时间倒序排列
        media_files = query.order_by(MediaFile.capture_time.desc()).all()
        
        result = []
        for file in media_files:
            result.append({
                'id': file.id,
                'filename': file.filename,
                'filepath': file.filepath,
                'filesize': file.filesize,
                'filetype': file.filetype,
                'create_time': file.create_time.isoformat() if file.create_time else None,
                'modify_time': file.modify_time.isoformat() if file.modify_time else None,
                'capture_time': file.capture_time.isoformat() if file.capture_time else None,
                'latitude': file.latitude,
                'longitude': file.longitude,
                'location_name': file.location_name,
                'album_id': file.album_id,
                'is_burst': file.is_burst,
                'burst_group_id': file.burst_group_id
            })
        
        db.close()
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        app.logger.error(f"Error in get_media_files: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/media/albums', methods=['GET'])
def get_albums():
    """获取相册列表"""
    try:
        db = SessionLocal()
        albums = db.query(Album).all()
        
        result = []
        for album in albums:
            # 统计相册中的文件数量
            file_count = db.query(MediaFile).filter(MediaFile.album_id == album.id).count()
            result.append({
                'id': album.id,
                'name': album.name,
                'path': album.path,
                'parent_id': album.parent_id,
                'level': album.level,
                'file_count': file_count
            })
        
        db.close()
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        app.logger.error(f"Error in get_albums: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/media/albums/<int:album_id>/files', methods=['GET'])
def get_album_files(album_id):
    """获取指定相册的文件"""
    try:
        db = SessionLocal()
        files = db.query(MediaFile).filter(MediaFile.album_id == album_id).all()
        
        result = []
        for file in files:
            result.append({
                'id': file.id,
                'filename': file.filename,
                'filepath': file.filepath,
                'filesize': file.filesize,
                'filetype': file.filetype,
                'capture_time': file.capture_time.isoformat() if file.capture_time else None
            })
        
        db.close()
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        app.logger.error(f"Error in get_album_files: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/media/locations', methods=['GET'])
def get_locations():
    """获取地理位置数据"""
    try:
        db = SessionLocal()
        # 获取有地理位置信息的文件，按位置分组
        files_with_location = db.query(MediaFile).filter(
            MediaFile.latitude.isnot(None),
            MediaFile.longitude.isnot(None)
        ).all()
        
        # 按位置聚合数据
        locations = {}
        for file in files_with_location:
            location_key = f"{file.latitude:.6f}_{file.longitude:.6f}"
            if location_key not in locations:
                locations[location_key] = {
                    'latitude': file.latitude,
                    'longitude': file.longitude,
                    'location_name': file.location_name,
                    'files': [],
                    'count': 0,
                    'latest_file': None
                }
            
            locations[location_key]['files'].append({
                'id': file.id,
                'filename': file.filename,
                'capture_time': file.capture_time.isoformat() if file.capture_time else None
            })
            locations[location_key]['count'] += 1
            
            # 更新最新文件
            if locations[location_key]['latest_file'] is None or \
               (file.capture_time and file.capture_time > locations[location_key]['latest_file']['capture_time']):
                locations[location_key]['latest_file'] = {
                    'id': file.id,
                    'filename': file.filename,
                    'capture_time': file.capture_time
                }
        
        # 转换为列表格式
        result = list(locations.values())
        
        db.close()
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        app.logger.error(f"Error in get_locations: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/tasks/scan', methods=['POST'])
def create_scan_task():
    """创建扫描任务"""
    try:
        data = request.get_json()
        source_path = data.get('source_path')
        target_path = data.get('target_path')
        folder_rules = data.get('folder_rules', [])
        file_types = data.get('file_types', ['jpg', 'jpeg', 'png', 'gif', 'mp4', 'mov', 'avi'])
        
        if not source_path or not target_path:
            return jsonify({'success': False, 'message': 'Source and target paths are required'}), 400
        
        if not os.path.exists(source_path):
            return jsonify({'success': False, 'message': 'Source path does not exist'}), 400
        
        # 确保目标路径存在
        os.makedirs(target_path, exist_ok=True)
        
        # 创建任务记录
        db = SessionLocal()
        task = Task(
            task_type='scan',
            status='pending',
            progress=0.0,
            config_json=json.dumps({'folder_rules': folder_rules, 'file_types': file_types}),
            source_path=source_path,
            target_path=target_path,
            created_time=datetime.now()
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        task_id = task.id
        db.close()
        
        # 启动异步任务
        task_manager.add_task(
            task_id,
            run_scan_task,
            task_id, source_path, target_path, folder_rules, file_types
        )
        
        return jsonify({'success': True, 'task_id': task_id})
    except Exception as e:
        app.logger.error(f"Error in create_scan_task: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/tasks/burst', methods=['POST'])
def create_burst_task():
    """创建连拍检测任务"""
    try:
        data = request.get_json()
        target_path = data.get('target_path')
        
        if not target_path:
            return jsonify({'success': False, 'message': 'Target path is required'}), 400
        
        if not os.path.exists(target_path):
            return jsonify({'success': False, 'message': 'Target path does not exist'}), 400
        
        # 创建任务记录
        db = SessionLocal()
        task = Task(
            task_type='burst',
            status='pending',
            progress=0.0,
            config_json='{}',
            source_path='',
            target_path=target_path,
            created_time=datetime.now()
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        task_id = task.id
        db.close()
        
        # 启动异步任务
        task_manager.add_task(
            task_id,
            run_burst_task,
            task_id, target_path
        )
        
        return jsonify({'success': True, 'task_id': task_id})
    except Exception as e:
        app.logger.error(f"Error in create_burst_task: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    """获取任务列表"""
    try:
        db = SessionLocal()
        tasks = db.query(Task).order_by(Task.created_time.desc()).all()
        
        result = []
        for task in tasks:
            result.append({
                'id': task.id,
                'task_type': task.task_type,
                'status': task.status,
                'progress': task.progress,
                'config_json': json.loads(task.config_json) if task.config_json else {},
                'source_path': task.source_path,
                'target_path': task.target_path,
                'created_time': task.created_time.isoformat() if task.created_time else None,
                'completed_time': task.completed_time.isoformat() if task.completed_time else None
            })
        
        db.close()
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        app.logger.error(f"Error in get_tasks: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/tasks/<int:task_id>/progress', methods=['GET'])
def get_task_progress(task_id):
    """获取任务进度"""
    try:
        db = SessionLocal()
        task = db.query(Task).filter(Task.id == task_id).first()
        
        if not task:
            return jsonify({'success': False, 'message': 'Task not found'}), 404
        
        result = {
            'id': task.id,
            'status': task.status,
            'progress': task.progress,
            'completed_time': task.completed_time.isoformat() if task.completed_time else None
        }
        
        db.close()
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        app.logger.error(f"Error in get_task_progress: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/config/folder-rules', methods=['GET'])
def get_folder_rules():
    """获取文件夹规则配置"""
    try:
        db = SessionLocal()
        config = db.query(Config).filter(Config.key == 'folder_rules').first()
        
        if config:
            rules = json.loads(config.value)
        else:
            # 默认规则
            rules = [
                {'type': 'filetype'},
                {'type': 'year'},
                {'type': 'month'}
            ]
        
        db.close()
        return jsonify({'success': True, 'data': rules})
    except Exception as e:
        app.logger.error(f"Error in get_folder_rules: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/config/folder-rules', methods=['POST'])
def update_folder_rules():
    """更新文件夹规则配置"""
    try:
        data = request.get_json()
        rules = data.get('rules', [])
        
        db = SessionLocal()
        config = db.query(Config).filter(Config.key == 'folder_rules').first()
        
        if config:
            config.value = json.dumps(rules)
        else:
            config = Config(
                key='folder_rules',
                value=json.dumps(rules),
                description='文件夹层级规则配置'
            )
            db.add(config)
        
        db.commit()
        db.close()
        
        return jsonify({'success': True})
    except Exception as e:
        app.logger.error(f"Error in update_folder_rules: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

# 后台任务函数
def run_scan_task(task_id, source_path, target_path, folder_rules, file_types):
    """执行扫描任务"""
    db = SessionLocal()
    task = db.query(Task).filter(Task.id == task_id).first()
    task.status = 'running'
    db.commit()
    
    try:
        # 获取所有匹配的文件
        all_files = []
        for root, _, files in os.walk(source_path):
            for file in files:
                file_ext = os.path.splitext(file)[1].lower()[1:]
                if file_ext in file_types:
                    all_files.append(os.path.join(root, file))
        
        total_files = len(all_files)
        processed_files = 0
        
        # 处理每个文件
        for file_path in all_files:
            file_info = get_file_info(file_path)
            if file_info:
                # 生成目标路径
                relative_path = generate_target_path(file_info, folder_rules)
                full_target_path = os.path.join(target_path, relative_path)
                
                # 确保目标目录存在
                os.makedirs(full_target_path, exist_ok=True)
                
                # 复制或移动文件
                target_file_path = os.path.join(full_target_path, file_info['filename'])
                
                # 如果文件已存在，添加数字后缀
                counter = 1
                base_name, ext = os.path.splitext(target_file_path)
                while os.path.exists(target_file_path):
                    target_file_path = f"{base_name}_{counter}{ext}"
                    counter += 1
                
                # 复制文件（也可以选择移动）
                shutil.copy2(file_path, target_file_path)
                
                # 更新文件信息中的路径
                file_info['filepath'] = target_file_path
                
                # 保存到数据库
                media_file = MediaFile(
                    filename=file_info['filename'],
                    filepath=file_info['filepath'],
                    filesize=file_info['filesize'],
                    filetype=file_info['filetype'],
                    create_time=file_info['create_time'],
                    modify_time=file_info['modify_time'],
                    capture_time=file_info['capture_time'],
                    latitude=file_info['latitude'],
                    longitude=file_info['longitude'],
                    location_name=file_info['location_name']
                )
                db.add(media_file)
                
                # 更新相册信息
                update_album_info(db, relative_path, media_file.id)
            
            processed_files += 1
            progress = (processed_files / total_files) * 100
            
            # 更新任务进度
            task.progress = progress
            if processed_files % 10 == 0:  # 每10个文件提交一次，避免频繁数据库操作
                db.commit()
        
        # 完成任务
        task.status = 'completed'
        task.progress = 100.0
        task.completed_time = datetime.now()
        db.commit()
        
    except Exception as e:
        app.logger.error(f"Scan task {task_id} failed: {str(e)}")
        task.status = 'failed'
        db.commit()
    finally:
        db.close()

def run_burst_task(task_id, target_path):
    """执行连拍检测任务"""
    db = SessionLocal()
    task = db.query(Task).filter(Task.id == task_id).first()
    task.status = 'running'
    db.commit()
    
    try:
        # 获取目标路径下的所有图片文件
        image_files = db.query(MediaFile).filter(
            MediaFile.filepath.like(f"{target_path}%"),
            MediaFile.filetype.in_(['jpg', 'jpeg', 'png'])
        ).order_by(MediaFile.capture_time).all()
        
        total_files = len(image_files)
        if total_files == 0:
            task.progress = 100.0
            task.status = 'completed'
            task.completed_time = datetime.now()
            db.commit()
            return
        
        # 连拍检测算法
        burst_groups = []
        current_group = []
        
        for i, file in enumerate(image_files):
            if not file.capture_time:
                continue
                
            if not current_group:
                current_group.append(file)
            else:
                # 计算与前一张照片的时间差
                last_file = current_group[-1]
                time_diff = (file.capture_time - last_file.capture_time).total_seconds()
                
                # 如果时间差小于2秒，认为是连拍
                if time_diff < 2.0:
                    current_group.append(file)
                else:
                    # 检查当前组是否满足连拍条件（至少3张照片）
                    if len(current_group) >= 3:
                        burst_groups.append(current_group)
                    current_group = [file]
        
        # 检查最后一个组
        if len(current_group) >= 3:
            burst_groups.append(current_group)
        
        # 处理连拍组
        group_id = 1
        processed_count = 0
        
        for group in burst_groups:
            for file in group:
                file.is_burst = True
                file.burst_group_id = group_id
                processed_count += 1
                
                # 更新进度
                progress = (processed_count / total_files) * 100
                task.progress = progress
                if processed_count % 10 == 0:
                    db.commit()
            
            group_id += 1
        
        # 完成任务
        task.status = 'completed'
        task.progress = 100.0
        task.completed_time = datetime.now()
        db.commit()
        
    except Exception as e:
        app.logger.error(f"Burst task {task_id} failed: {str(e)}")
        task.status = 'failed'
        db.commit()
    finally:
        db.close()

def update_album_info(db, relative_path, media_file_id):
    """更新相册信息"""
    try:
        path_parts = relative_path.split(os.sep)
        current_path = ""
        parent_id = None
        
        for level, part in enumerate(path_parts):
            current_path = os.path.join(current_path, part) if current_path else part
            
            # 查找或创建相册
            album = db.query(Album).filter(
                Album.path == current_path,
                Album.parent_id == parent_id
            ).first()
            
            if not album:
                album = Album(
                    name=part,
                    path=current_path,
                    parent_id=parent_id,
                    level=level + 1
                )
                db.add(album)
                db.commit()
                db.refresh(album)
            
            parent_id = album.id
        
        # 更新媒体文件的相册ID为最内层相册
        if parent_id:
            media_file = db.query(MediaFile).filter(MediaFile.id == media_file_id).first()
            if media_file:
                media_file.album_id = parent_id
    except Exception as e:
        app.logger.error(f"Failed to update album info: {str(e)}")

# 网页路由 - 所有前端路由都通过app/前缀访问
@app.route('/app/')
def app_index():
    """应用首页路由，返回前端index.html"""
    return send_from_directory('dist', 'index.html')

@app.route('/app/<path:path>')
def app_routes(path):
    """应用路由，处理所有以app/开头的路由，将它们指向前端index.html以支持Vue路由"""
    # 对于app/下的所有路由，返回index.html让Vue Router处理
    return send_from_directory('dist', 'index.html')

# 静态文件路由 - 直接访问，不经过app前缀
@app.route('/assets/<path:path>')
def static_assets(path):
    """静态资源路由"""
    return send_from_directory('dist/assets', path)

# 媒体文件路由 - 处理photos路径下的媒体文件
@app.route('/photos/<path:path>')
def media_files(path):
    """媒体文件路由，用于处理模拟数据中的图片和视频文件"""
    # 在实际应用中，这里应该指向真实的媒体文件存储位置
    # 由于是演示环境，我们可以返回一个默认的占位图片或404
    return '', 404

# 根路径重定向到app路径
@app.route('/')
def root():
    """根路径重定向到应用首页"""
    return redirect('/app/')



def run_npm_build():
    """
    执行npm run build命令来构建前端应用
    """
    try:
        print("正在执行npm run build以更新前端代码...")
        # 获取当前目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # 执行npm run build命令
        process = subprocess.run(
            ['npm', 'run', 'build'],
            cwd=current_dir,
            capture_output=True,
            text=True,
            check=True
        )
        print("npm run build执行成功!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"npm run build执行失败: {e}")
        print(f"错误输出: {e.stderr}")
        return False
    except Exception as e:
        print(f"执行npm run build时发生错误: {str(e)}")
        return False

# 检查是否是从npm run dev模式启动的
# 通过环境变量检测是否是开发模式
IS_DEV_MODE = os.environ.get('VITE_DEV_MODE') == 'true'

# 启动应用
if __name__ == '__main__':
    # 获取debug参数，如果没有指定则默认为True
    debug_mode = len(sys.argv) > 1 and sys.argv[1] == '--debug' or True
    
    # # 在debug模式下自动执行npm run build
    # if debug_mode:
    #     run_npm_build()
    
    # 使用端口5001避免冲突
    app.run(debug=debug_mode, host='0.0.0.0', port=5001)