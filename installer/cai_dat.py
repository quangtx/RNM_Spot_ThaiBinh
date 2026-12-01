# -*- coding: utf-8 -*-
"""
Bo cai dat plugin "RNM SPOT" vao QGIS.

Viec no lam, dung ba viec:
  1. Chep thu muc plugin vao ho so nguoi dung cua QGIS
     (%APPDATA%\\QGIS\\QGIS3\\profiles\\<ho so>\\python\\plugins\\rnm_spot)
  2. Bat plugin trong QGIS3.ini de lan sau mo QGIS la co san trong
     Processing Toolbox
  3. Kiem tra Python cua QGIS co du scikit-learn / scipy / joblib khong,
     thieu thi cai bang pip vao thu muc rieng cua nguoi dung (khong can quyen
     quan tri)

Khong dong vao thu muc cai dat QGIS, khong sua registry, go ra cung sach.
"""

import os
import shutil
import subprocess
import sys
import threading
import glob

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

TEN_PLUGIN = 'rnm_spot'
TEN_HIEN = 'RNM SPOT — Ranh giới rừng ngập mặn'
PHIEN_BAN = '1.2.3'
THU_VIEN = ('scikit-learn', 'scipy', 'joblib')
NHAP_KHAU = {'scikit-learn': 'sklearn', 'scipy': 'scipy', 'joblib': 'joblib'}


# ── Tim cac thu muc lien quan ────────────────────────────────────────────
def nguon_plugin():
    """Thu muc rnm_spot di kem: trong file exe hoac canh file .py."""
    goc = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    for ung_vien in (os.path.join(goc, TEN_PLUGIN),
                     os.path.join(os.path.dirname(goc), TEN_PLUGIN)):
        if os.path.isdir(ung_vien):
            return ung_vien
    return None


def thu_muc_ho_so():
    """Danh sach ho so QGIS cua nguoi dung."""
    goc = os.path.join(os.environ.get('APPDATA', ''), 'QGIS', 'QGIS3',
                       'profiles')
    if not os.path.isdir(goc):
        return []
    ds = [os.path.join(goc, t) for t in sorted(os.listdir(goc))
          if os.path.isdir(os.path.join(goc, t))]
    ds.sort(key=lambda p: (os.path.basename(p) != 'default',
                           os.path.basename(p)))
    return ds


def python_qgis():
    """Danh sach python.exe cua cac ban QGIS tim thay tren may."""
    mau = []
    for o in ('C:\\Program Files', 'C:\\Program Files (x86)', 'C:\\'):
        mau += glob.glob(os.path.join(o, 'QGIS*', 'bin', 'python.exe'))
        mau += glob.glob(os.path.join(o, 'QGIS*', 'apps', 'Python*',
                                      'python.exe'))
    mau += glob.glob('C:\\OSGeo4W*\\bin\\python.exe')
    mau += glob.glob('C:\\OSGeo4W*\\apps\\Python*\\python.exe')
    r = os.environ.get('OSGEO4W_ROOT')
    if r:
        mau.append(os.path.join(r, 'bin', 'python.exe'))
    ra, thay = [], set()
    for p in mau:
        p = os.path.normpath(p)
        if os.path.exists(p) and p.lower() not in thay:
            thay.add(p.lower())
            ra.append(p)
    # Uu tien bin\python.exe (co sau day DLL cua QGIS)
    ra.sort(key=lambda p: (os.sep + 'bin' + os.sep not in p.lower(), p))
    return ra


def bat_trong_ini(profile, log):
    """Ghi rnm_spot=true vao muc [PythonPlugins] cua QGIS3.ini."""
    ini = os.path.join(profile, 'QGIS', 'QGIS3.ini')
    khoa = '%s=true' % TEN_PLUGIN
    if not os.path.exists(ini):
        os.makedirs(os.path.dirname(ini), exist_ok=True)
        with open(ini, 'w', encoding='utf-8') as f:
            f.write('[PythonPlugins]\n%s\n' % khoa)
        log('  Tao moi QGIS3.ini va bat plugin.')
        return
    with open(ini, encoding='utf-8', errors='surrogateescape') as f:
        dong = f.read().splitlines()

    def la_muc(d):
        s = d.strip()
        return s.startswith('[') and s.endswith(']')

    dau = next((i for i, d in enumerate(dong)
                if d.strip().lower() == '[pythonplugins]'), None)
    if dau is None:
        dong += ['[PythonPlugins]', khoa]
    else:
        cuoi = next((i for i in range(dau + 1, len(dong)) if la_muc(dong[i])),
                    len(dong))
        cu = next((i for i in range(dau + 1, cuoi)
                   if dong[i].strip().lower().startswith(TEN_PLUGIN + '=')),
                  None)
        if cu is None:
            dong.insert(cuoi, khoa)
        else:
            dong[cu] = khoa
    with open(ini, 'w', encoding='utf-8', errors='surrogateescape') as f:
        f.write('\n'.join(dong) + '\n')
    log('  Da bat plugin trong %s' % ini)


def dang_chay_qgis():
    try:
        r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq qgis-bin.exe'],
                           capture_output=True, text=True,
                           creationflags=getattr(subprocess,
                                                 'CREATE_NO_WINDOW', 0))
        return 'qgis-bin.exe' in (r.stdout or '')
    except Exception:
        return False


# ── Giao dien ────────────────────────────────────────────────────────────
class BoCaiDat(tk.Tk):

    def __init__(self):
        tk.Tk.__init__(self)
        self.title('Cài đặt %s %s' % (TEN_HIEN, PHIEN_BAN))
        self.geometry('760x560')
        self.minsize(700, 520)
        try:
            self.call('tk', 'scaling', 1.3)
        except Exception:
            pass

        khung = ttk.Frame(self, padding=14)
        khung.pack(fill='both', expand=True)

        ttk.Label(khung, text=TEN_HIEN, font=('Segoe UI', 13, 'bold')
                  ).pack(anchor='w')
        ttk.Label(khung, wraplength=700, foreground='#444',
                  text='Cài bộ thuật toán khoanh ranh giới rừng ngập mặn vào '
                       'Processing Toolbox của QGIS. Ảnh đầu vào chỉ cần ba '
                       'kênh nhìn thấy R, G, B — không cần kênh cận hồng '
                       'ngoại.').pack(anchor='w', pady=(2, 12))

        o1 = ttk.LabelFrame(khung, text=' Hồ sơ QGIS để cài vào ', padding=10)
        o1.pack(fill='x')
        self.profile = tk.StringVar()
        ds = thu_muc_ho_so()
        self.cb_profile = ttk.Combobox(o1, textvariable=self.profile,
                                       values=ds, width=78)
        self.cb_profile.pack(side='left', fill='x', expand=True)
        if ds:
            self.cb_profile.current(0)
        ttk.Button(o1, text='Chọn...', width=9,
                   command=self.chon_profile).pack(side='left', padx=(8, 0))

        o2 = ttk.LabelFrame(khung, text=' Python của QGIS (để kiểm tra thư viện) ',
                            padding=10)
        o2.pack(fill='x', pady=(10, 0))
        self.python = tk.StringVar()
        dsp = python_qgis()
        self.cb_python = ttk.Combobox(o2, textvariable=self.python,
                                      values=dsp, width=78)
        self.cb_python.pack(side='left', fill='x', expand=True)
        if dsp:
            self.cb_python.current(0)
        ttk.Button(o2, text='Chọn...', width=9,
                   command=self.chon_python).pack(side='left', padx=(8, 0))

        o3 = ttk.Frame(khung)
        o3.pack(fill='x', pady=12)
        self.nut_cai = ttk.Button(o3, text='Cài đặt', command=self.cai_dat)
        self.nut_cai.pack(side='left')
        self.nut_tv = ttk.Button(o3, text='Cài thư viện còn thiếu',
                                 command=self.cai_thu_vien)
        self.nut_tv.pack(side='left', padx=8)
        self.nut_go = ttk.Button(o3, text='Gỡ plugin', command=self.go_cai)
        self.nut_go.pack(side='left')
        ttk.Button(o3, text='Đóng', command=self.destroy).pack(side='right')

        self.txt = tk.Text(khung, height=14, wrap='word', bg='#111',
                           fg='#d8d8d8', insertbackground='#d8d8d8',
                           font=('Consolas', 9))
        self.txt.pack(fill='both', expand=True)
        self.log('Bộ cài đặt %s phiên bản %s' % (TEN_HIEN, PHIEN_BAN))
        if not ds:
            self.log('! Chưa thấy hồ sơ QGIS nào trong %APPDATA%\\QGIS\\QGIS3\\'
                     'profiles. Mở QGIS một lần rồi chạy lại, hoặc bấm '
                     '"Chọn..." để trỏ tay.')
        else:
            self.log('Tìm thấy %d hồ sơ QGIS, %d bản Python của QGIS.'
                     % (len(ds), len(dsp)))
        self.kiem_tra_thu_vien()

    # ── tien ich ────────────────────────────────────────────────────
    def log(self, s=''):
        self.txt.insert('end', s + '\n')
        self.txt.see('end')
        self.update_idletasks()

    def khoa_nut(self, tat):
        for n in (self.nut_cai, self.nut_tv, self.nut_go):
            n.configure(state='disabled' if tat else 'normal')
        self.update_idletasks()

    def chon_profile(self):
        d = filedialog.askdirectory(title='Chọn thư mục hồ sơ QGIS')
        if d:
            self.profile.set(os.path.normpath(d))

    def chon_python(self):
        f = filedialog.askopenfilename(title='Chọn python.exe của QGIS',
                                       filetypes=[('python.exe', 'python.exe')])
        if f:
            self.python.set(os.path.normpath(f))

    def chay(self, lenh):
        return subprocess.run(lenh, capture_output=True, text=True,
                              creationflags=getattr(subprocess,
                                                    'CREATE_NO_WINDOW', 0))

    def chay_python(self, py, tham_so):
        """
        Goi Python cua QGIS cho dung cach.

        Khong goi thang bin\\python.exe duoc: no can bien moi truong cua
        OSGeo4W (PYTHONHOME, PATH...) moi chay noi, khong thi bao "Python path
        configuration". Vi the uu tien python-qgis.bat nam canh no, chinh la
        file lo viec dung moi truong ay.
        """
        thu_muc = os.path.dirname(py)
        for ten in ('python-qgis.bat', 'python-qgis-ltr.bat'):
            bat = os.path.join(thu_muc, ten)
            if os.path.exists(bat):
                return self.chay([bat] + tham_so)
        return self.chay([py] + tham_so)

    # ── cac viec chinh ──────────────────────────────────────────────
    def kiem_tra_thu_vien(self, im_lang=False):
        py = self.python.get()
        if not py or not os.path.exists(py):
            if not im_lang:
                self.log('! Chưa chỉ được python.exe của QGIS, bỏ qua bước '
                         'kiểm tra thư viện.')
            return None
        # Ghi ra file tam roi chay, khoi vuong vao chuyen nhay dau cua cmd
        ma = ('import importlib.util\n'
              'print("THIEU:" + "|".join(t for t in %r '
              'if importlib.util.find_spec(t) is None))\n'
              % (tuple(NHAP_KHAU[t] for t in THU_VIEN),))
        tam = os.path.join(os.environ.get('TEMP', '.'), '_rnm_kiem_tv.py')
        try:
            with open(tam, 'w', encoding='utf-8') as f:
                f.write(ma)
        except Exception as e:
            self.log('! Không ghi được file tạm: %s' % e)
            return None
        r = self.chay_python(py, [tam])
        dong = [d for d in (r.stdout or '').splitlines()
                if d.startswith('THIEU:')]
        if not dong:
            self.log('! Không chạy được Python của QGIS: %s'
                     % ((r.stderr or r.stdout or '').strip()[:300]))
            return None
        thieu = [t for t in dong[0][6:].strip().split('|') if t]
        if thieu:
            nguoc = {v: k for k, v in NHAP_KHAU.items()}
            self.log('! Python của QGIS còn THIẾU: %s — bấm "Cài thư viện còn '
                     'thiếu".' % ', '.join(nguoc[t] for t in thieu))
        else:
            self.log('  Python của QGIS đã có đủ scikit-learn, scipy, joblib.')
        return thieu

    def cai_dat(self):
        nguon = nguon_plugin()
        if not nguon:
            messagebox.showerror('Lỗi', 'Không tìm thấy dữ liệu plugin kèm '
                                        'theo bộ cài.')
            return
        prof = self.profile.get().strip()
        if not prof or not os.path.isdir(prof):
            messagebox.showerror('Lỗi', 'Chưa chọn hồ sơ QGIS hợp lệ.')
            return
        if dang_chay_qgis():
            if not messagebox.askyesno(
                    'QGIS đang mở',
                    'QGIS đang chạy. Nên đóng QGIS rồi cài, nếu không plugin '
                    'chỉ xuất hiện sau khi khởi động lại.\n\nVẫn cài tiếp?'):
                return
        self.khoa_nut(True)
        try:
            dich = os.path.join(prof, 'python', 'plugins', TEN_PLUGIN)
            self.log('\nCài vào: %s' % dich)
            os.makedirs(os.path.dirname(dich), exist_ok=True)
            if os.path.isdir(dich):
                shutil.rmtree(dich, ignore_errors=True)
                self.log('  Đã xoá bản cũ.')
            shutil.copytree(nguon, dich,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            n = sum(len(f) for _, _, f in os.walk(dich))
            self.log('  Đã chép %d file.' % n)
            bat_trong_ini(prof, self.log)
            self.kiem_tra_thu_vien(im_lang=True)
            self.log('\nXONG. Mở QGIS, vào Processing Toolbox, nhóm '
                     '"RNM SPOT".')
            self.log('Nếu QGIS đang mở: Plugins → Manage and Install Plugins '
                     '→ Installed, tích "%s".' % TEN_HIEN)
            messagebox.showinfo('Xong', 'Đã cài plugin vào QGIS.\n\nMở QGIS và '
                                        'tìm nhóm "RNM SPOT" trong Processing '
                                        'Toolbox.')
        except Exception as e:
            self.log('! LỖI: %s' % e)
            messagebox.showerror('Lỗi', str(e))
        finally:
            self.khoa_nut(False)

    def cai_thu_vien(self):
        py = self.python.get().strip()
        if not py or not os.path.exists(py):
            messagebox.showerror('Lỗi', 'Chưa chỉ được python.exe của QGIS.')
            return
        thieu = self.kiem_tra_thu_vien(im_lang=True)
        if thieu is None:
            return
        if not thieu:
            messagebox.showinfo('Đủ rồi', 'Python của QGIS đã có đủ thư viện.')
            return
        nguoc = {v: k for k, v in NHAP_KHAU.items()}
        goi = [nguoc[t] for t in thieu]
        if not messagebox.askyesno(
                'Cài thư viện',
                'Sẽ tải và cài %s vào thư mục riêng của người dùng bằng pip '
                '(cần Internet, không cần quyền quản trị). Tiếp tục?'
                % ', '.join(goi)):
            return
        self.khoa_nut(True)
        threading.Thread(target=self._pip, args=(py, goi), daemon=True).start()

    def _pip(self, py, goi):
        try:
            self.log('\nĐang cài: %s ...' % ' '.join(goi))
            r = self.chay_python(py, ['-m', 'pip', 'install', '--user'] + goi)
            for d in (r.stdout or '').splitlines()[-12:]:
                self.log('  ' + d)
            if r.returncode != 0:
                for d in (r.stderr or '').splitlines()[-12:]:
                    self.log('  ' + d)
                self.log('! pip không thành công. Thử mở "OSGeo4W Shell" bằng '
                         'quyền quản trị rồi gõ:')
                self.log('    python -m pip install %s' % ' '.join(goi))
            else:
                self.log('  Cài xong.')
                self.kiem_tra_thu_vien(im_lang=True)
        except Exception as e:
            self.log('! LỖI: %s' % e)
        finally:
            self.khoa_nut(False)

    def go_cai(self):
        prof = self.profile.get().strip()
        dich = os.path.join(prof, 'python', 'plugins', TEN_PLUGIN)
        if not os.path.isdir(dich):
            messagebox.showinfo('Không có', 'Hồ sơ này chưa cài plugin.')
            return
        if not messagebox.askyesno('Gỡ plugin', 'Xoá %s ?' % dich):
            return
        try:
            shutil.rmtree(dich)
            self.log('\nĐã gỡ: %s' % dich)
            self.log('Thư viện Python cài thêm vẫn giữ nguyên, không xoá.')
        except Exception as e:
            self.log('! LỖI: %s' % e)
            messagebox.showerror('Lỗi', str(e))


def cai_im_lang(go=False):
    """Cai (hoac go) khong mo giao dien, danh cho cai dat hang loat.

        CaiDat_RNM_SPOT_1.0.exe /cai     — cai vao moi ho so QGIS tim thay
        CaiDat_RNM_SPOT_1.0.exe /go      — go khoi moi ho so

    Nhat ky ghi vao %TEMP%\\cai_dat_rnm_spot.log, ma thoat 0 la thanh cong.
    """
    dong = []

    def log(s=''):
        dong.append(s)

    ma = 0
    try:
        ds = thu_muc_ho_so()
        if not ds:
            log('! Khong tim thay ho so QGIS nao.')
            ma = 2
        nguon = nguon_plugin()
        if nguon is None and not go:
            log('! Khong tim thay du lieu plugin kem theo.')
            ma = 3
        for prof in ds if ma == 0 else []:
            dich = os.path.join(prof, 'python', 'plugins', TEN_PLUGIN)
            if go:
                if os.path.isdir(dich):
                    shutil.rmtree(dich, ignore_errors=True)
                    log('Da go: %s' % dich)
                continue
            os.makedirs(os.path.dirname(dich), exist_ok=True)
            if os.path.isdir(dich):
                shutil.rmtree(dich, ignore_errors=True)
            shutil.copytree(nguon, dich,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            bat_trong_ini(prof, log)
            log('Da cai: %s' % dich)
    except Exception as e:
        log('! LOI: %s' % e)
        ma = 1
    try:
        with open(os.path.join(os.environ.get('TEMP', '.'),
                               'cai_dat_rnm_spot.log'), 'w',
                  encoding='utf-8') as f:
            f.write('\n'.join(dong) + '\n')
    except Exception:
        pass
    return ma


if __name__ == '__main__':
    co = [a.lower().lstrip('-/') for a in sys.argv[1:]]
    if 'cai' in co or 'go' in co:
        sys.exit(cai_im_lang(go='go' in co))
    BoCaiDat().mainloop()
