"""
黑色跳跳球游戏辅助工具 - 颜色检测版
使用颜色+形状检测，比模板匹配更直接有效
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import webbrowser
import time
from pynput import keyboard
import pyautogui
import os
from datetime import datetime
from config import *

current_dir = os.path.dirname(os.path.abspath(__file__))

class GameAssistant:
    def __init__(self):
        self.screenshot = None
        self.screenshot_hsv = None
        self.screenshot_gray = None
        self.key_pressed = False
        
        # 用于鼠标选择
        self.selecting = False
        self.start_point = None
        self.end_point = None
        self.full_screenshot = None
        self.clone = None
        # 星星模板轮廓缓存
        self.star_template_contours = None
        
    def open_game(self):
        """打开游戏"""
        print(f"\n正在打开游戏...")
        try:
            webbrowser.open(GAME_URL)
            print(f"✓ 浏览器已打开")
        except Exception as e:
            print(f"✗ 错误: {e}")
        
    def capture_full_screenshot(self):
        """获取全屏截图用于选择"""
        try:
            screenshot = pyautogui.screenshot()
            self.full_screenshot = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            h, w = self.full_screenshot.shape[:2]
            print(f"✓ 全屏截图成功 - 分辨率: {w}x{h}px")
            return True
        except Exception as e:
            print(f"✗ 全屏截图失败: {e}")
            return False
    
    def mouse_callback(self, event, x, y, flags, param):
        """鼠标回调函数 - 处理区域选择"""
        if event == cv2.EVENT_LBUTTONDOWN:
            self.selecting = True
            self.start_point = (x, y)
            print(f"  开始点: ({x}, {y})")
        
        elif event == cv2.EVENT_MOUSEMOVE:
            if self.selecting:
                self.clone = self.full_screenshot.copy()
                cv2.rectangle(self.clone, self.start_point, (x, y), (0, 255, 0), 2)
                cv2.imshow("选择截图区域 (拖动鼠标选择) - 按ESC取消", self.clone)
        
        elif event == cv2.EVENT_LBUTTONUP:
            self.selecting = False
            self.end_point = (x, y)
            print(f"  结束点: ({x}, {y})")
            
            self.clone = self.full_screenshot.copy()
            cv2.rectangle(self.clone, self.start_point, self.end_point, (0, 255, 0), 2)
            cv2.imshow("选择截图区域 (拖动鼠标选择) - 按ESC取消", self.clone)
    
    def select_region(self):
        """让用户自由选择截图区域"""
        if self.full_screenshot is None:
            print("✗ 无法选择区域")
            return False
        
        print("\n" + "="*50)
        print("🖱 请在图片上拖动鼠标选择截图区域")
        print("="*50)
        
        window_name = "选择截图区域 (拖动鼠标选择) - 按ESC取消"
        cv2.namedWindow(window_name)
        cv2.setMouseCallback(window_name, self.mouse_callback)
        
        self.clone = self.full_screenshot.copy()
        cv2.imshow(window_name, self.clone)
        
        while True:
            key = cv2.waitKey(1) & 0xFF
            
            if key == 27:  # ESC键
                print("✓ 已取消选择")
                cv2.destroyWindow(window_name)
                return False
            
            if self.start_point is not None and self.end_point is not None:
                cv2.destroyWindow(window_name)
                
                x1, y1 = self.start_point
                x2, y2 = self.end_point
                
                x1, x2 = min(x1, x2), max(x1, x2)
                y1, y2 = min(y1, y2), max(y1, y2)
                
                if x2 - x1 < 50 or y2 - y1 < 50:
                    print("✗ 选择区域太小（最小50x50）")
                    self.start_point = None
                    self.end_point = None
                    return False
                
                # 裁剪
                self.screenshot = self.full_screenshot[y1:y2, x1:x2]
                self.screenshot_hsv = cv2.cvtColor(self.screenshot, cv2.COLOR_BGR2HSV)
                self.screenshot_gray = cv2.cvtColor(self.screenshot, cv2.COLOR_BGR2GRAY)
                
                print(f"✓ 区域已选择: ({x1}, {y1}) 到 ({x2}, {y2}), 大小: {x2-x1}x{y2-y1}px")
                
                self.start_point = None
                self.end_point = None
                
                return True
    
    def detect_black_ball(self):
        """检测黑色球 - 通过颜色+圆形检测"""
        if self.screenshot is None:
            return None
        
        try:
            # 检测黑色（低亮度）
            lower_black = np.array([0, 0, 0])
            upper_black = np.array([180, 255, 80])  # H任意, S任意, V<80（暗）
            
            mask = cv2.inRange(self.screenshot_hsv, lower_black, upper_black)
            
            # 形态学操作
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            
            # 检测轮廓
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            best_circle = None
            max_area = 0
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area < 30 or area > 5000:  # 过滤大小
                    continue
                
                # 检测圆形度
                (x, y), radius = cv2.minEnclosingCircle(contour)
                circularity = area / (np.pi * radius ** 2) if radius > 0 else 0
                
                # 圆形球的圆形度应该接近1
                if circularity > 0.6 and area > max_area:
                    max_area = area
                    best_circle = (int(x - radius), int(y - radius), int(2*radius), int(2*radius), circularity)
            
            return best_circle
        except:
            return None
    
    def detect_stars(self):
        """检测星星 - 颜色检测（黄色+高亮白并集）"""
        if self.screenshot is None:
            return None
        
        try:
            results = []
            hsv = self.screenshot_hsv
            # 黄色主体 + 高亮白光并集，适应渐变高光的星形
            lower_yellow = np.array([10, 60, 100], dtype=np.uint8)
            upper_yellow = np.array([45, 255, 255], dtype=np.uint8)
            lower_white  = np.array([0,  0, 200], dtype=np.uint8)
            upper_white  = np.array([180, 60, 255], dtype=np.uint8)
            mask_yellow = cv2.inRange(hsv, lower_yellow, upper_yellow)
            mask_white  = cv2.inRange(hsv, lower_white,  upper_white)
            mask = cv2.bitwise_or(mask_yellow, mask_white)
            
            # 形态学：闭合两次增强连通性，再开一次去噪
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            for _ in range(2):
                mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel, iterations=1)
            
            # 检测轮廓
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # 加载模板轮廓（用于形状相似度过滤）
            self._load_star_template_contours()
            template_contours = self.star_template_contours or []

            for contour in contours:
                area = cv2.contourArea(contour)
                # 放宽面积以覆盖大小不同的星形
                if area < 30 or area > 12000:
                    continue
                
                x, y, w, h = cv2.boundingRect(contour)
                # 尺寸范围放宽
                if w < 8 or h < 8 or w > 250 or h > 250:
                    continue
                
                # 宽高比限制：星形通常近似方形
                ratio = max(w, h) / min(w, h) if min(w, h) > 0 else 0
                if ratio > 3.0:
                    continue
                
                # 形状紧凑性过滤（略放宽）
                perimeter = cv2.arcLength(contour, True)
                if perimeter > 0:
                    circularity = 4 * np.pi * area / (perimeter * perimeter)
                    if circularity < 0.25:
                        continue
                # 顶点数量（星形通常边界顶点较多）
                epsilon = 0.02 * perimeter if perimeter > 0 else 0
                approx = cv2.approxPolyDP(contour, epsilon, True)
                vertices = len(approx)
                if vertices < 5 or vertices > 20:
                    continue
                # 凸包实心度（星形有凹陷，solidity不接近1）
                hull = cv2.convexHull(contour)
                hull_area = cv2.contourArea(hull)
                if hull_area <= 0:
                    continue
                solidity = area / hull_area
                if solidity < 0.45 or solidity > 0.95:
                    continue
                # 与模板的形状相似度（可选，越小越相似）
                shape_sim = 1.0
                if template_contours:
                    sims = [cv2.matchShapes(contour, tc, cv2.CONTOURS_MATCH_I1, 0.0) for tc in template_contours]
                    shape_sim = min(sims) if sims else 1.0
                    if shape_sim > 0.85:  # 再放宽相似度阈值，提升召回
                        continue
                # 颜色比例过滤：候选框内的黄+白亮比例
                box_mask = mask[y:y+h, x:x+w]
                color_ratio = float(cv2.countNonZero(box_mask)) / float(max(w*h, 1))
                if color_ratio < 0.14:
                    continue
                
                confidence = min(area / 1200, 1.0) * (1.0 - min(shape_sim, 0.60)) / 0.60 * (0.5 + 0.5*min(color_ratio/0.6, 1.0))
                results.append((x, y, w, h, confidence))
            
            # NMS 去重；不足3时依次合并模板与 ORB 回退
            if results:
                # 先做稍严格的NMS，再做中心/包含去重
                results = self._nms_boxes(results, iou_threshold=0.30)
                results = self._dedupe_boxes(results)
                merged = list(results)
                if len(merged) < 3:
                    fallback_t = self.detect_stars_template_fallback() or []
                    merged += list(fallback_t)
                    merged = self._nms_boxes(merged, iou_threshold=0.30)
                    merged = self._dedupe_boxes(merged)
                if len(merged) < 3:
                    fallback_o = self.detect_stars_orb_fallback() or []
                    merged += list(fallback_o)
                    merged = self._nms_boxes(merged, iou_threshold=0.30)
                    merged = self._dedupe_boxes(merged)
                merged.sort(key=lambda r: r[4], reverse=True)
                return merged[:3]
            # 颜色法未命中，依次尝试模板与 ORB 回退
            fb_t = self.detect_stars_template_fallback() or []
            if len(fb_t) < 3:
                fb_o = self.detect_stars_orb_fallback() or []
                merged = list(fb_t) + list(fb_o)
                merged = self._nms_boxes(merged, iou_threshold=0.30)
                merged = self._dedupe_boxes(merged)
                merged.sort(key=lambda r: r[4], reverse=True)
                return merged[:3] if merged else None
            fb_t.sort(key=lambda r: r[4], reverse=True)
            return fb_t[:3]
        except Exception as e:
            print(f"  [星星检测异常] {e}")
            return None

    def _load_star_template_contours(self):
        """加载星星模板的主轮廓（一次性）"""
        if self.star_template_contours is not None:
            return
        try:
            star_dir = os.path.join(current_dir, 'star')
            if not os.path.isdir(star_dir):
                self.star_template_contours = []
                return
            if 'STAR_TEMPLATE_PATH' in globals() and STAR_TEMPLATE_PATH and os.path.exists(STAR_TEMPLATE_PATH):
                files = [STAR_TEMPLATE_PATH]
            else:
                files = [f for f in os.listdir(star_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            contours = []
            lower_yellow = np.array([10, 60, 100], dtype=np.uint8)
            upper_yellow = np.array([45, 255, 255], dtype=np.uint8)
            lower_white  = np.array([0,  0, 200], dtype=np.uint8)
            upper_white  = np.array([180, 60, 255], dtype=np.uint8)
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            for fname in files:
                p = fname if os.path.isabs(fname) else os.path.join(star_dir, fname)
                try:
                    data = np.fromfile(p, dtype=np.uint8)
                    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
                except Exception:
                    img = None
                if img is None:
                    continue
                hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
                mask_y = cv2.inRange(hsv, lower_yellow, upper_yellow)
                mask_w = cv2.inRange(hsv, lower_white,  upper_white)
                mask = cv2.bitwise_or(mask_y, mask_w)
                mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)
                mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel, iterations=1)
                cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if not cnts:
                    continue
                cnt = max(cnts, key=cv2.contourArea)
                contours.append(cnt)
            self.star_template_contours = contours
        except Exception:
            self.star_template_contours = []

    def _nms_boxes(self, boxes, iou_threshold=0.4):
        """对候选框做简单NMS，boxes=[(x,y,w,h,score), ...]"""
        if not boxes:
            return []
        boxes = sorted(boxes, key=lambda b: b[4], reverse=True)
        selected = []
        def iou(a, b):
            ax1, ay1, aw, ah = a[0], a[1], a[2], a[3]
            bx1, by1, bw, bh = b[0], b[1], b[2], b[3]
            ax2, ay2 = ax1 + aw, ay1 + ah
            bx2, by2 = bx1 + bw, by1 + bh
            inter_x1 = max(ax1, bx1)
            inter_y1 = max(ay1, by1)
            inter_x2 = min(ax2, bx2)
            inter_y2 = min(ay2, by2)
            inter_w = max(0, inter_x2 - inter_x1)
            inter_h = max(0, inter_y2 - inter_y1)
            inter_area = inter_w * inter_h
            area_a = aw * ah
            area_b = bw * bh
            union = area_a + area_b - inter_area
            return inter_area / union if union > 0 else 0
        for box in boxes:
            keep = True
            for s in selected:
                if iou(box, s) > iou_threshold:
                    keep = False
                    break
            if keep:
                selected.append(box)
        return selected

    def _dedupe_boxes(self, boxes):
        """额外去重：用中心距离与包含关系合并重复候选"""
        if not boxes:
            return []
        boxes = sorted(boxes, key=lambda b: b[4], reverse=True)
        def center(b):
            return (b[0] + b[2] / 2.0, b[1] + b[3] / 2.0)
        def contains(a, b):
            ax1, ay1, aw, ah = a[0], a[1], a[2], a[3]
            bx1, by1, bw, bh = b[0], b[1], b[2], b[3]
            ax2, ay2 = ax1 + aw, ay1 + ah
            bx2, by2 = bx1 + bw, by1 + bh
            return (bx1 >= ax1 and by1 >= ay1 and bx2 <= ax2 and by2 <= ay2)
        selected = []
        for box in boxes:
            keep = True
            cx, cy = center(box)
            for s in selected:
                scx, scy = center(s)
                d = ((cx - scx) ** 2 + (cy - scy) ** 2) ** 0.5
                size_ref = 0.5 * min(min(box[2], box[3]), min(s[2], s[3]))
                thr = max(12.0, size_ref)
                if d <= thr or contains(s, box) or contains(box, s):
                    keep = False
                    break
            if keep:
                selected.append(box)
        return selected

    def detect_stars_template_fallback(self):
        """模板匹配回退：在颜色法失败时使用多尺度模板匹配"""
        try:
            if self.screenshot is None:
                return None
            screenshot_gray = self.screenshot_gray
            h_img, w_img = screenshot_gray.shape[:2]
            star_dir = os.path.join(current_dir, 'star')
            if not os.path.isdir(star_dir):
                return None
            if 'STAR_TEMPLATE_PATH' in globals() and STAR_TEMPLATE_PATH and os.path.exists(STAR_TEMPLATE_PATH):
                template_files = [STAR_TEMPLATE_PATH]
            else:
                template_files = [f for f in os.listdir(star_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            if not template_files:
                return None
            candidates = []
            # 适配更小星星与旋转：更小尺度 + 更多角度
            scales = [0.4, 0.5, 0.6, 0.7, 0.85, 0.95, 1.0, 1.15, 1.30]
            angles = [-90, -75, -60, -45, -30, -15, 0, 15, 30, 45, 60, 75, 90]
            threshold = 0.46
            # 颜色验证参数（黄色+白亮并集）
            lower_yellow = np.array([10, 60, 100], dtype=np.uint8)
            upper_yellow = np.array([45, 255, 255], dtype=np.uint8)
            lower_white  = np.array([0,  0, 200], dtype=np.uint8)
            upper_white  = np.array([180, 60, 255], dtype=np.uint8)
            for fname in template_files:
                t_path = fname if os.path.isabs(fname) else os.path.join(star_dir, fname)
                # 兼容中文路径读取
                try:
                    data = np.fromfile(t_path, dtype=np.uint8)
                    tpl = cv2.imdecode(data, cv2.IMREAD_COLOR)
                except Exception:
                    tpl = None
                if tpl is None:
                    continue
                tpl_gray = cv2.cvtColor(tpl, cv2.COLOR_BGR2GRAY)
                th, tw = tpl_gray.shape[:2]
                for ang in angles:
                    # 扩展画布，避免旋转后裁剪
                    diag = int(np.hypot(th, tw))
                    canvas = np.zeros((diag, diag), dtype=np.uint8)
                    y0 = (diag - th) // 2
                    x0 = (diag - tw) // 2
                    canvas[y0:y0+th, x0:x0+tw] = tpl_gray
                    M = cv2.getRotationMatrix2D((diag/2, diag/2), ang, 1.0)
                    tpl_rot = cv2.warpAffine(canvas, M, (diag, diag), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                    for s in scales:
                        tw_s = max(int(diag * s), 8)
                        th_s = max(int(diag * s), 8)
                        if tw_s >= w_img or th_s >= h_img:
                            continue
                        tpl_s = cv2.resize(tpl_rot, (tw_s, th_s), interpolation=cv2.INTER_AREA)
                        res = cv2.matchTemplate(screenshot_gray, tpl_s, cv2.TM_CCOEFF_NORMED)
                        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
                        if max_val >= threshold:
                            x, y = max_loc
                            # 颜色比验证
                            roi_hsv = self.screenshot_hsv[y:y+th_s, x:x+tw_s]
                            if roi_hsv.size == 0:
                                continue
                            mask_y = cv2.inRange(roi_hsv, lower_yellow, upper_yellow)
                            mask_w = cv2.inRange(roi_hsv, lower_white,  upper_white)
                            mask = cv2.bitwise_or(mask_y, mask_w)
                            color_ratio = float(cv2.countNonZero(mask)) / float(tw_s * th_s)
                            if color_ratio < 0.10:  # 排除颜色不符的高分匹配
                                continue
                            # 限制星星大小（70x70以下，稍作余量）
                            if tw_s > 90 or th_s > 90:
                                continue
                            candidates.append((x, y, tw_s, th_s, float(max_val)))
            # NMS去重并返回前3
            candidates = self._nms_boxes(candidates, iou_threshold=0.30)
            if candidates:
                candidates.sort(key=lambda c: c[4], reverse=True)
                return candidates[:3]
            return None
        except Exception as e:
            print(f"  [星星模板匹配异常] {e}")
            return None

    def detect_stars_orb_fallback(self):
        """ORB 特征点回退：对模板与截图做特征匹配，聚类候选并颜色验证"""
        try:
            if self.screenshot is None:
                return None
            screenshot_gray = self.screenshot_gray
            h_img, w_img = screenshot_gray.shape[:2]
            star_dir = os.path.join(current_dir, 'star')
            if not os.path.isdir(star_dir):
                return None

            # 选择模板：优先绝对路径
            if 'STAR_TEMPLATE_PATH' in globals() and STAR_TEMPLATE_PATH and os.path.exists(STAR_TEMPLATE_PATH):
                t_path = STAR_TEMPLATE_PATH
            else:
                files = [f for f in os.listdir(star_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
                if not files:
                    return None
                t_path = os.path.join(star_dir, files[0])

            # 读取模板（兼容中文路径）
            try:
                data = np.fromfile(t_path, dtype=np.uint8)
                tpl_color = cv2.imdecode(data, cv2.IMREAD_COLOR)
            except Exception:
                tpl_color = None
            if tpl_color is None:
                return None
            tpl_gray = cv2.cvtColor(tpl_color, cv2.COLOR_BGR2GRAY)

            # ORB 特征
            orb = cv2.ORB_create(nfeatures=1000)
            kp_t, des_t = orb.detectAndCompute(tpl_gray, None)
            kp_i, des_i = orb.detectAndCompute(screenshot_gray, None)
            if des_t is None or des_i is None:
                return None

            # BF 匹配 + ratio test
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
            matches = bf.knnMatch(des_t, des_i, k=2)
            good = []
            for m_n in matches:
                if len(m_n) < 2:
                    continue
                m, n = m_n
                if m.distance < 0.75 * n.distance:
                    good.append(m)
            if len(good) < 6:
                return None

            # 简单半径聚类（根据截图坐标）
            points = [kp_i[m.trainIdx].pt for m in good]
            radius = 50.0
            clusters = []
            for pt in points:
                assigned = False
                for cl in clusters:
                    # 若与聚类任一点距离小于半径则归入该簇
                    for q in cl:
                        dx = pt[0] - q[0]
                        dy = pt[1] - q[1]
                        if dx*dx + dy*dy <= radius*radius:
                            cl.append(pt)
                            assigned = True
                            break
                    if assigned:
                        break
                if not assigned:
                    clusters.append([pt])

            # 生成候选框：过滤簇大小、颜色比例与尺寸
            lower_yellow = np.array([10, 60, 100], dtype=np.uint8)
            upper_yellow = np.array([45, 255, 255], dtype=np.uint8)
            lower_white  = np.array([0,  0, 200], dtype=np.uint8)
            upper_white  = np.array([180, 60, 255], dtype=np.uint8)
            candidates = []
            for cl in clusters:
                if len(cl) < 4:
                    continue
                xs = [p[0] for p in cl]
                ys = [p[1] for p in cl]
                x1 = max(int(min(xs)) - 6, 0)
                y1 = max(int(min(ys)) - 6, 0)
                x2 = min(int(max(xs)) + 6, w_img - 1)
                y2 = min(int(max(ys)) + 6, h_img - 1)
                w = max(x2 - x1, 1)
                h = max(y2 - y1, 1)
                # 尺寸限制（结合小星星）
                if w > 110 or h > 110 or w < 14 or h < 14:
                    continue
                roi_hsv = self.screenshot_hsv[y1:y1+h, x1:x1+w]
                if roi_hsv.size == 0:
                    continue
                mask_y = cv2.inRange(roi_hsv, lower_yellow, upper_yellow)
                mask_w = cv2.inRange(roi_hsv, lower_white,  upper_white)
                mask = cv2.bitwise_or(mask_y, mask_w)
                color_ratio = float(cv2.countNonZero(mask)) / float(w * h)
                if color_ratio < 0.10:
                    continue
                score = min(len(cl) / 20.0, 1.0) * (0.5 + 0.5*min(color_ratio/0.6, 1.0))
                candidates.append((x1, y1, w, h, score))

            candidates = self._nms_boxes(candidates, iou_threshold=0.30)
            if candidates:
                candidates.sort(key=lambda c: c[4], reverse=True)
                return candidates[:3]
            return None
        except Exception as e:
            print(f"  [星星 ORB 回退异常] {e}")
            return None
    
    def detect_destination(self):
        """检测终点 - 通过黑白格子检测"""
        if self.screenshot is None:
            return None
        
        try:
            # 改进：同时检测黑白区域，更适合棋盘格
            lower_black = np.array([0, 0, 0], dtype=np.uint8)
            upper_black = np.array([180, 120, 150], dtype=np.uint8)  # 放宽暗色范围
            lower_white = np.array([0, 0, 180], dtype=np.uint8)
            upper_white = np.array([180, 60, 255], dtype=np.uint8)
            
            mask_b = cv2.inRange(self.screenshot_hsv, lower_black, upper_black)
            mask_w = cv2.inRange(self.screenshot_hsv, lower_white, upper_white)
            # 合并黑白掩码，检测棋盘格区域
            mask = cv2.bitwise_or(mask_b, mask_w)
            
            # 形态学操作
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            for _ in range(2):
                mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
                mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            
            # 检测轮廓
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            rectangles = []
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area < 50 or area > 300000:  # 进一步扩大范围
                    continue
                
                x, y, w, h = cv2.boundingRect(contour)
                if w < 10 or h < 10:  # 降低最小尺寸要求
                    continue
                
                # 检查宽高比（终点应该是长方形）
                ratio = max(w, h) / min(w, h) if min(w, h) > 0 else 0
                # 更宽松的宽高比检查
                if ratio < 0.7 or ratio > 8:  # 放宽范围
                    continue
                
                # 用圆形度排除球（比仅宽高比更稳）
                perimeter = cv2.arcLength(contour, True)
                circularity = (4 * np.pi * area / (perimeter * perimeter)) if perimeter > 0 else 0
                if circularity > 0.85:  # 稍微放宽，避免误排除
                    continue
                
                # 矩形度（终点更像矩形而非细碎块）
                rectangularity = area / float(w * h)
                if rectangularity < 0.25:  # 降低要求
                    continue
                
                # 验证区域内是否有黑白棋盘格特征
                roi_hsv = self.screenshot_hsv[y:y+h, x:x+w]
                if roi_hsv.size == 0:
                    continue
                roi_mask_b = cv2.inRange(roi_hsv, lower_black, upper_black)
                roi_mask_w = cv2.inRange(roi_hsv, lower_white, upper_white)
                total = float(w * h)
                black_ratio = float(cv2.countNonZero(roi_mask_b)) / total
                white_ratio = float(cv2.countNonZero(roi_mask_w)) / total
                # 棋盘格应该有黑白两种颜色
                if black_ratio < 0.05 or white_ratio < 0.05:
                    continue
                
                # 边缘密度检查：棋盘格有较多边缘
                roi_gray = self.screenshot_gray[y:y+h, x:x+w]
                edges = cv2.Canny(roi_gray, 50, 150)
                edge_density = float(cv2.countNonZero(edges)) / total
                if edge_density < 0.005:  # 降低边缘密度要求
                    continue
                
                score = min(area / 80000, 1.0) * rectangularity * min(black_ratio, white_ratio) * (0.5 + 0.5*min(edge_density/0.06, 1.0))
                rectangles.append((x, y, w, h, score, area))
            
            # 找除了球之外最大的矩形；若未命中，使用棋盘格/模板回退
            if rectangles:
                rectangles.sort(key=lambda r: r[5], reverse=True)
                return rectangles[0][:5]
            # 主方法未命中时，调用棋盘格+边缘密度回退
            fallback = self.detect_destination_checker_fallback(exclude_box=None)
            if fallback:
                return fallback
            # 再尝试模板回退
            return self.detect_destination_template_fallback(exclude_box=None)
        except Exception as e:
            print(f"  [终点检测异常] {e}")
            return None

    def detect_destination_excluding(self, exclude_box=None):
        """检测终点（可排除与指定框重叠的候选）"""
        if self.screenshot is None:
            return None
        try:
            # 改进：同时检测黑白区域
            lower_black = np.array([0, 0, 0], dtype=np.uint8)
            upper_black = np.array([180, 120, 150], dtype=np.uint8)
            lower_white = np.array([0, 0, 180], dtype=np.uint8)
            upper_white = np.array([180, 60, 255], dtype=np.uint8)
            
            mask_b = cv2.inRange(self.screenshot_hsv, lower_black, upper_black)
            mask_w = cv2.inRange(self.screenshot_hsv, lower_white, upper_white)
            mask = cv2.bitwise_or(mask_b, mask_w)
            
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            for _ in range(2):
                mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
                mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            rectangles = []

            def iou_box(a, b):
                ax1, ay1, aw, ah = a
                bx1, by1, bw, bh = b
                ax2, ay2 = ax1 + aw, ay1 + ah
                bx2, by2 = bx1 + bw, by1 + bh
                inter_x1 = max(ax1, bx1)
                inter_y1 = max(ay1, by1)
                inter_x2 = min(ax2, bx2)
                inter_y2 = min(ay2, by2)
                inter_w = max(0, inter_x2 - inter_x1)
                inter_h = max(0, inter_y2 - inter_y1)
                inter_area = inter_w * inter_h
                area_a = aw * ah
                area_b = bw * bh
                union = area_a + area_b - inter_area
                return inter_area / union if union > 0 else 0

            for contour in contours:
                area = cv2.contourArea(contour)
                if area < 50 or area > 300000:
                    continue
                x, y, w, h = cv2.boundingRect(contour)
                if w < 10 or h < 10:
                    continue
                ratio = max(w, h) / min(w, h) if min(w, h) > 0 else 0
                if ratio < 0.7 or ratio > 8:
                    continue
                perimeter = cv2.arcLength(contour, True)
                circularity = (4 * np.pi * area / (perimeter * perimeter)) if perimeter > 0 else 0
                if circularity > 0.85:
                    continue
                rectangularity = area / float(w * h)
                if rectangularity < 0.25:
                    continue
                
                # 验证黑白棋盘格特征
                roi_hsv = self.screenshot_hsv[y:y+h, x:x+w]
                if roi_hsv.size == 0:
                    continue
                roi_mask_b = cv2.inRange(roi_hsv, lower_black, upper_black)
                roi_mask_w = cv2.inRange(roi_hsv, lower_white, upper_white)
                total = float(w * h)
                black_ratio = float(cv2.countNonZero(roi_mask_b)) / total
                white_ratio = float(cv2.countNonZero(roi_mask_w)) / total
                if black_ratio < 0.05 or white_ratio < 0.05:
                    continue
                
                # 边缘密度检查
                roi_gray = self.screenshot_gray[y:y+h, x:x+w]
                edges = cv2.Canny(roi_gray, 50, 150)
                edge_density = float(cv2.countNonZero(edges)) / total
                if edge_density < 0.005:
                    continue
                
                # 排除与传入框重叠的候选（例如黑球框）
                if exclude_box is not None:
                    if iou_box((x, y, w, h), exclude_box) > 0.5:
                        continue
                
                score = min(area / 80000, 1.0) * rectangularity * min(black_ratio, white_ratio) * (0.5 + 0.5*min(edge_density/0.06, 1.0))
                rectangles.append((x, y, w, h, score, area))

            if rectangles:
                rectangles.sort(key=lambda r: r[5], reverse=True)
                return rectangles[0][:5]
            # 回退：联合黑白棋盘格检测
            fallback = self.detect_destination_checker_fallback(exclude_box)
            if fallback:
                return fallback
            # 再尝试模板回退
            return self.detect_destination_template_fallback(exclude_box)
        except Exception as e:
            print(f"  [终点排除检测异常] {e}")
            return None

    def detect_destination_checker_fallback(self, exclude_box=None):
        """回退方法：通过黑白棋盘格联合比例检测终点"""
        if self.screenshot is None:
            return None
        try:
            hsv = self.screenshot_hsv
            lower_black = np.array([0, 0, 0], dtype=np.uint8)
            upper_black = np.array([180, 110, 120], dtype=np.uint8)
            lower_white = np.array([0, 0, 200], dtype=np.uint8)
            upper_white = np.array([180, 50, 255], dtype=np.uint8)
            mask_b = cv2.inRange(hsv, lower_black, upper_black)
            mask_w = cv2.inRange(hsv, lower_white, upper_white)

            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            for _ in range(2):
                mask_b = cv2.morphologyEx(mask_b, cv2.MORPH_CLOSE, kernel)
                mask_b = cv2.morphologyEx(mask_b, cv2.MORPH_OPEN, kernel)
                mask_w = cv2.morphologyEx(mask_w, cv2.MORPH_CLOSE, kernel)
                mask_w = cv2.morphologyEx(mask_w, cv2.MORPH_OPEN, kernel)

            mask_comb = cv2.bitwise_or(mask_b, mask_w)
            contours, _ = cv2.findContours(mask_comb, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            candidates = []

            def iou_box(a, b):
                ax1, ay1, aw, ah = a
                bx1, by1, bw, bh = b
                ax2, ay2 = ax1 + aw, ay1 + ah
                bx2, by2 = bx1 + bw, by1 + bh
                inter_x1 = max(ax1, bx1)
                inter_y1 = max(ay1, by1)
                inter_x2 = min(ax2, bx2)
                inter_y2 = min(ay2, by2)
                inter_w = max(0, inter_x2 - inter_x1)
                inter_h = max(0, inter_y2 - inter_y1)
                inter_area = inter_w * inter_h
                area_a = aw * ah
                area_b = bw * bh
                union = area_a + area_b - inter_area
                return inter_area / union if union > 0 else 0

            for contour in contours:
                area = cv2.contourArea(contour)
                if area < 200 or area > 300000:
                    continue
                x, y, w, h = cv2.boundingRect(contour)
                if w < 20 or h < 20:
                    continue
                rectangularity = area / float(w * h)
                if rectangularity < 0.30:
                    continue
                roi_b = mask_b[y:y+h, x:x+w]
                roi_w = mask_w[y:y+h, x:x+w]
                total = float(w * h)
                black_ratio = float(cv2.countNonZero(roi_b)) / total
                white_ratio = float(cv2.countNonZero(roi_w)) / total
                # 比例进一步放宽，防止低对比度漏检
                if black_ratio < 0.05 or white_ratio < 0.05:
                    continue
                # 边缘密度检查：棋盘格有较多水平/垂直边
                roi_gray = self.screenshot_gray[y:y+h, x:x+w]
                edges = cv2.Canny(roi_gray, 50, 150)
                edge_density = float(cv2.countNonZero(edges)) / total
                if edge_density < 0.008:
                    continue
                if exclude_box is not None and iou_box((x, y, w, h), exclude_box) > 0.5:
                    continue
                score = rectangularity * min(black_ratio, white_ratio) * (0.5 + 0.5*min(edge_density/0.06, 1.0))
                candidates.append((x, y, w, h, score, area))

            if candidates:
                candidates.sort(key=lambda r: r[5], reverse=True)
                return candidates[0][:5]
            return None
        except:
            return None

    def detect_destination_template_fallback(self, exclude_box=None):
        """回退方法：模板匹配终点棋盘格（多尺度）"""
        if self.screenshot is None:
            return None
        try:
            # 优先使用配置的绝对路径
            if 'DESTINATION_TEMPLATE_PATH' in globals() and DESTINATION_TEMPLATE_PATH and os.path.exists(DESTINATION_TEMPLATE_PATH):
                files = [DESTINATION_TEMPLATE_PATH]
            else:
                dest_dir = os.path.join(current_dir, 'Destination')
                if not os.path.isdir(dest_dir):
                    return None
                files = [f for f in os.listdir(dest_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            if not files:
                return None

            gray = self.screenshot_gray
            hsv = self.screenshot_hsv
            h_img, w_img = gray.shape[:2]
            scales = [0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3]  # 增加更多尺度
            threshold = 0.65  # 降低阈值，提高召回率
            candidates = []

            def iou_box(a, b):
                ax1, ay1, aw, ah = a
                bx1, by1, bw, bh = b
                ax2, ay2 = ax1 + aw, ay1 + ah
                bx2, by2 = bx1 + bw, by1 + bh
                inter_x1 = max(ax1, bx1)
                inter_y1 = max(ay1, by1)
                inter_x2 = min(ax2, bx2)
                inter_y2 = min(ay2, by2)
                inter_w = max(0, inter_x2 - inter_x1)
                inter_h = max(0, inter_y2 - inter_y1)
                inter_area = inter_w * inter_h
                area_a = aw * ah
                area_b = bw * bh
                union = area_a + area_b - inter_area
                return inter_area / union if union > 0 else 0

            lower_black = np.array([0, 0, 0], dtype=np.uint8)
            upper_black = np.array([180, 120, 135], dtype=np.uint8)
            lower_white = np.array([0, 0, 200], dtype=np.uint8)
            upper_white = np.array([180, 60, 255], dtype=np.uint8)

            for fname in files:
                # 如果是绝对路径则直接使用，否则拼接目录路径
                p = fname if os.path.isabs(fname) else os.path.join(current_dir, 'Destination', fname)
                try:
                    data = np.fromfile(p, dtype=np.uint8)
                    tpl_color = cv2.imdecode(data, cv2.IMREAD_COLOR)
                except Exception:
                    tpl_color = None
                if tpl_color is None:
                    continue
                tpl_gray = cv2.cvtColor(tpl_color, cv2.COLOR_BGR2GRAY)
                th, tw = tpl_gray.shape[:2]
                for s in scales:
                    tw_s = max(int(tw * s), 8)
                    th_s = max(int(th * s), 8)
                    tpl_s = cv2.resize(tpl_gray, (tw_s, th_s), interpolation=cv2.INTER_AREA)
                    if tpl_s.shape[0] < 8 or tpl_s.shape[1] < 8:
                        continue
                    res = cv2.matchTemplate(gray, tpl_s, cv2.TM_CCOEFF_NORMED)
                    loc = np.where(res >= threshold)
                    for y in loc[0]:
                        for x in loc[1]:
                            x1, y1 = int(x), int(y)
                            w0, h0 = int(tw_s), int(th_s)
                            if x1 + w0 > w_img or y1 + h0 > h_img:
                                continue
                            # 颜色比例与边缘密度验证
                            roi_hsv = hsv[y1:y1+h0, x1:x1+w0]
                            if roi_hsv.size == 0:
                                continue
                            mask_b = cv2.inRange(roi_hsv, lower_black, upper_black)
                            mask_w = cv2.inRange(roi_hsv, lower_white, upper_white)
                            total = float(w0 * h0)
                            black_ratio = float(cv2.countNonZero(mask_b)) / total
                            white_ratio = float(cv2.countNonZero(mask_w)) / total
                            if min(black_ratio, white_ratio) < 0.03:  # 降低颜色比例要求
                                continue
                            roi_gray = gray[y1:y1+h0, x1:x1+w0]
                            edges = cv2.Canny(roi_gray, 50, 150)
                            edge_density = float(cv2.countNonZero(edges)) / total
                            if edge_density < 0.004:  # 降低边缘密度要求
                                continue
                            if exclude_box is not None and iou_box((x1, y1, w0, h0), exclude_box) > 0.5:
                                continue
                            score = float(res[y, x]) * (0.5 + 0.5*min(edge_density/0.06, 1.0)) * min(black_ratio, white_ratio)
                            candidates.append((x1, y1, w0, h0, score))

            candidates = self._nms_boxes(candidates, iou_threshold=0.30)
            if candidates:
                candidates.sort(key=lambda c: c[4], reverse=True)
                return candidates[0]
            return None
        except Exception as e:
            print(f"  [终点模板回退异常] {e}")
            import traceback
            traceback.print_exc()
            return None

    def get_font(self, size=FONT_SIZE_SMALL):
        """获取字体"""
        for font_path in FONT_PATHS:
            if os.path.exists(font_path):
                try:
                    return ImageFont.truetype(font_path, size)
                except:
                    continue
        return ImageFont.load_default()
    
    def draw_annotations(self):
        """绘制标注"""
        if self.screenshot is None:
            print("未进行截图")
            return
        
        output_dir = os.path.join(current_dir, 'output')
        if not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir)
            except:
                pass
        
        result_image = self.screenshot.copy()
        text_tasks = []  # (text, x, y, bgr_color)
        
        print("\n检测结果:")
        print("-" * 50)
        
        detection_count = 0
        
        # 1. 检测黑球
        ball_result = self.detect_black_ball()
        if ball_result:
            detection_count += 1
            x, y, w, h, confidence = ball_result
            color = COLORS['ball']
            label = LABELS['ball']
            
            # 绘制方框
            cv2.rectangle(result_image, (x, y), (x+w, y+h), color, DRAW_BOX_THICKNESS)
            cv2.circle(result_image, (x+w//2, y+h//2), 4, color, -1)
            
            # 记录文字任务（使用PIL绘制以支持中文）
            text_tasks.append((f"{label} ({x},{y})", x+5, max(y-15, 20), color))
            text_tasks.append((USER_NAME, x+5, max(y-35, 5), color))
            
            print(f"✓ {label:6} | 位置: ({x:4},{y:4}) | 大小: {w:3}x{h:3} | 信心: {confidence:.2f}")
        else:
            print(f"✗ 黑球     | 未检测到")
        
        # 2. 检测星星（可能有多个）
        stars_results = self.detect_stars()
        if stars_results:
            detection_count += 1
            color = COLORS['star']
            label = LABELS['star']
            
            # 标注所有检测到的星星
            for idx, (x, y, w, h, confidence) in enumerate(stars_results):
                # 绘制方框
                cv2.rectangle(result_image, (x, y), (x+w, y+h), color, DRAW_BOX_THICKNESS)
                cv2.circle(result_image, (x+w//2, y+h//2), 4, color, -1)
                
                # 记录文字任务（PIL中文）
                text_tasks.append((f"{label}#{idx+1} ({x},{y})", x+5, max(y-15, 20), color))
                text_tasks.append((USER_NAME, x+5, max(y-35, 5), color))
                
                print(f"✓ {label:6}#{idx+1} | 位置: ({x:4},{y:4}) | 大小: {w:3}x{h:3} | 信心: {confidence:.2f}")
        else:
            print(f"✗ 星星     | 未检测到")
        
        # 3. 检测终点（排除与黑球重叠的候选）
        if ball_result:
            bx, by, bw, bh, _ = ball_result
            dest_result = self.detect_destination_excluding((bx, by, bw, bh))
        else:
            dest_result = self.detect_destination()
        if dest_result:
            detection_count += 1
            x, y, w, h, confidence = dest_result
            color = COLORS['destination']
            label = LABELS['destination']
            
            # 绘制方框
            cv2.rectangle(result_image, (x, y), (x+w, y+h), color, DRAW_BOX_THICKNESS)
            cv2.circle(result_image, (x+w//2, y+h//2), 4, color, -1)
            
            # 记录文字任务（PIL中文）
            text_tasks.append((f"{label} ({x},{y})", x+5, max(y-15, 20), color))
            text_tasks.append((USER_NAME, x+5, max(y-35, 5), color))
            
            print(f"✓ {label:6} | 位置: ({x:4},{y:4}) | 大小: {w:3}x{h:3} | 信心: {confidence:.2f}")
        else:
            print(f"✗ 终点     | 未检测到")
        
        print("-" * 50)
        
        # 使用PIL绘制中文文字并保存
        if SAVE_RESULT:
            try:
                pil_result = Image.fromarray(cv2.cvtColor(result_image, cv2.COLOR_BGR2RGB))
                draw = ImageDraw.Draw(pil_result)
                font = self.get_font(size=FONT_SIZE_SMALL)
                for text, tx, ty, bgr in text_tasks:
                    rgb = (int(bgr[2]), int(bgr[1]), int(bgr[0]))
                    draw.text((tx, ty), text, fill=rgb, font=font)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                output_filename = f"result_{timestamp}.png"
                output_path = os.path.join(output_dir, output_filename)
                pil_result.save(output_path)
                print(f"\n✓ 已保存: output/{output_filename}")
            except Exception as e:
                print(f"\n✗ 保存失败: {e}")
        
        return detection_count > 0
    
    def on_space_pressed(self):
        """空格键按下"""
        if not self.key_pressed:
            self.key_pressed = True
            print("\n按下空格 → 开始截图...")
            print("=" * 50)
            
            if self.capture_full_screenshot():
                if self.select_region():
                    self.draw_annotations()
                else:
                    print("✗ 已取消操作")
            
            self.key_pressed = False
    
    def listen_for_space(self):
        """监听空格键"""
        def on_press(key):
            try:
                if key == keyboard.Key.space:
                    self.on_space_pressed()
            except AttributeError:
                pass
        
        print("="*50)
        print("🎮 游戏辅助工具已启动 [颜色检测版]")
        print("="*50)
        print(f"用户: {USER_NAME}")
        print(f"检测方法: 颜色+形状检测")
        print("  🔴 黑球     → 颜色检测 (黑色) + 圆形检测")
        print("  🟠 星星     → 颜色检测 (黄色)")
        print("  🟢 终点格子 → 边缘检测 + 轮廓")
        print("-"*50)
        print("按空格键 → 全屏截图 + 自由选择区域 + 检测")
        print("按Ctrl+C → 退出")
        print("="*50 + "\n")
        
        listener = keyboard.Listener(on_press=on_press)
        listener.start()
        
        try:
            while True:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n程序已退出")
            listener.stop()

def main():
    """主函数"""
    print("\n" + "╔" + "="*48 + "╗")
    print("║" + "  黑色跳跳球游戏辅助工具 - 颜色检测版".center(48) + "║")
    print("╚" + "="*48 + "╝\n")
    
    assistant = GameAssistant()
    assistant.open_game()
    
    print(f"等待游戏加载 {GAME_LOAD_TIME} 秒...\n")
    for i in range(GAME_LOAD_TIME, 0, -1):
        print(f"倒计时: {i}s", end='\r')
        time.sleep(1)
    print("               ")
    
    assistant.listen_for_space()

if __name__ == "__main__":
    main()
