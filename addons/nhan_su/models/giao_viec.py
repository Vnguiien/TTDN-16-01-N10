# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import date
import logging

_logger = logging.getLogger(__name__)


class GiaoViec(models.Model):
    _name = 'giao_viec'
    _description = 'Bảng chứa thông tin giao việc'
    _rec_name = 'tieu_de'

    # Thông tin cơ bản
    tieu_de = fields.Char("Tiêu đề", required=True)
    mo_ta = fields.Text("Mô tả công việc", required=True)
    yeu_cau = fields.Text("Yêu cầu xử lý")
    
    # Thời gian
    ngay_tao = fields.Date("Ngày tạo", required=True, default=lambda self: fields.Date.today())
    ngay_bat_dau = fields.Date("Ngày bắt đầu", required=True)
    han_xu_ly = fields.Date("Hạn xử lý", required=True)
    ngay_hoan_thanh = fields.Date("Ngày hoàn thành")
    
    # Liên kết với Nhân Sự (QLNS)
    nhan_vien_giao_id = fields.Many2one(
        'nhan_vien', 
        string="Người giao việc", 
        required=True,
        help="Nhân viên giao công việc"
    )
    nhan_vien_nhan_id = fields.Many2one(
        'nhan_vien', 
        string="Người nhận việc", 
        required=True,
        help="Nhân viên nhận công việc"
    )
    phong_ban_id = fields.Many2one(
        'phong_ban',
        string="Phòng ban",
        required=False,
        help="Phòng ban thực hiện công việc"
    )
    chuc_vu_id = fields.Many2one(
        'chuc_vu',
        string="Chức vụ",
        required=False,
        help="Chức vụ liên quan"
    )
    
    # Liên kết với Quản Lý Văn Bản (QLVB)
    van_ban_den_ids = fields.Many2many(
        'van_ban_den',
        'giao_viec_van_ban_den_rel',
        'giao_viec_id',
        'van_ban_den_id',
        string="Văn bản đến liên quan",
        help="Danh sách văn bản đến liên quan đến công việc này"
    )
    van_ban_di_ids = fields.Many2many(
        'van_ban_di',
        'giao_viec_van_ban_di_rel',
        'giao_viec_id',
        'van_ban_di_id',
        string="Văn bản đi liên quan",
        help="Danh sách văn bản đi liên quan đến công việc này"
    )
    ho_so_ids = fields.Many2many(
        'ho_so',
        'giao_viec_ho_so_rel',
        'giao_viec_id',
        'ho_so_id',
        string="Hồ sơ liên quan",
        help="Danh sách hồ sơ liên quan"
    )
    
    # Trạng thái công việc
    tinh_trang = fields.Selection([
        ('chua_bat_dau', 'Chưa bắt đầu'),
        ('dang_xu_ly', 'Đang xử lý'),
        ('tam_dung', 'Tạm dừng'),
        ('hoan_thanh', 'Hoàn thành'),
        ('huy', 'Hủy'),
    ], string='Tình trạng', default='chua_bat_dau', required=True)
    
    trang_thai = fields.Selection([
        ('dung_han', 'Đúng hạn'),
        ('qua_han', 'Quá hạn'),
        ('hoan_thanh', 'Hoàn thành'),
        ('huy', 'Hủy'),
    ], string='Trạng thái', compute="_compute_trang_thai", store=True, readonly=True)
    
    # Ưu tiên
    do_uu_tien = fields.Selection([
        ('thap', 'Thấp'),
        ('trung_binh', 'Trung bình'),
        ('cao', 'Cao'),
        ('rat_cao', 'Rất cao'),
    ], string='Độ ưu tiên', default='trung_binh')
    
    # Ghi chú
    ghi_chu = fields.Text("Ghi chú")
    
    # Đánh giá
    danh_gia = fields.Text("Đánh giá")
    diem_so = fields.Float("Điểm số", digits=(3, 1), default=0)
    
    # Lịch sử
    lich_su_ids = fields.One2many(
        'giao_viec.lich_su',
        'giao_viec_id',
        string="Lịch sử thay đổi",
        readonly=True
    )
    
    # Tính toán các trường
    so_ngay_thuc_hien = fields.Integer(
        "Số ngày thực hiện",
        compute="_compute_so_ngay_thuc_hien",
        store=True
    )
    con_lai_ngay = fields.Integer(
        "Còn lại (ngày)",
        compute="_compute_con_lai_ngay",
        store=False
    )
    
    @api.depends('ngay_hoan_thanh', 'han_xu_ly', 'tinh_trang')
    def _compute_trang_thai(self):
        """Tính toán trạng thái công việc dựa trên ngày hoàn thành và hạn xử lý"""
        today = date.today()
        
        for record in self:
            if record.tinh_trang == 'huy':
                record.trang_thai = 'huy'
            elif record.ngay_hoan_thanh:
                if record.han_xu_ly and record.ngay_hoan_thanh > record.han_xu_ly:
                    record.trang_thai = 'qua_han'
                else:
                    record.trang_thai = 'hoan_thanh'
            elif record.han_xu_ly and today > record.han_xu_ly:
                record.trang_thai = 'qua_han'
            else:
                record.trang_thai = 'dung_han'
    
    @api.depends('ngay_bat_dau', 'ngay_hoan_thanh')
    def _compute_so_ngay_thuc_hien(self):
        """Tính số ngày thực hiện công việc"""
        for record in self:
            if record.ngay_bat_dau and record.ngay_hoan_thanh:
                delta = record.ngay_hoan_thanh - record.ngay_bat_dau
                record.so_ngay_thuc_hien = delta.days
            else:
                record.so_ngay_thuc_hien = 0
    
    @api.depends('han_xu_ly')
    def _compute_con_lai_ngay(self):
        """Tính số ngày còn lại đến hạn xử lý"""
        today = date.today()
        
        for record in self:
            if record.han_xu_ly:
                delta = record.han_xu_ly - today
                record.con_lai_ngay = delta.days
            else:
                record.con_lai_ngay = 0
    
    @api.model
    def create(self, vals):
        """Ghi lại lịch sử tạo công việc"""
        result = super(GiaoViec, self).create(vals)
        
        # Ghi vào lịch sử
        self.env['giao_viec.lich_su'].create({
            'giao_viec_id': result.id,
            'hanh_dong': 'tao',
            'mo_ta': f"Tạo công việc: {result.tieu_de}",
            'nguoi_tao': self.env.user.id,
            'ngay_tao': fields.Datetime.now(),
        })
        
        return result
    
    def write(self, vals):
        """Ghi lại lịch sử cập nhật công việc"""
        # Ghi vào lịch sử những trường đã thay đổi
        if vals:
            for record in self:
                changed_fields = []
                for field_name, field_value in vals.items():
                    old_value = record[field_name]
                    if old_value != field_value:
                        changed_fields.append(f"{field_name}: {old_value} → {field_value}")
                
                if changed_fields:
                    mo_ta = "Cập nhật: " + ", ".join(changed_fields)
                    self.env['giao_viec.lich_su'].create({
                        'giao_viec_id': record.id,
                        'hanh_dong': 'cap_nhat',
                        'mo_ta': mo_ta,
                        'nguoi_tao': self.env.user.id,
                        'ngay_tao': fields.Datetime.now(),
                    })
        
        return super(GiaoViec, self).write(vals)


class GiaoViecLichSu(models.Model):
    """Model lưu lịch sử các thay đổi của công việc được giao"""
    _name = 'giao_viec.lich_su'
    _description = 'Lịch sử thay đổi công việc được giao'
    _rec_name = 'mo_ta'
    _order = 'ngay_tao desc'

    giao_viec_id = fields.Many2one(
        'giao_viec',
        string="Công việc",
        required=True,
        ondelete='cascade'
    )
    hanh_dong = fields.Selection([
        ('tao', 'Tạo mới'),
        ('cap_nhat', 'Cập nhật'),
        ('hoan_thanh', 'Hoàn thành'),
        ('xoa', 'Xóa'),
        ('nhan_y_kien', 'Nhận ý kiến'),
    ], string='Hành động', required=True)
    mo_ta = fields.Text("Mô tả", required=True)
    nguoi_tao = fields.Many2one(
        'res.users',
        string="Người thực hiện",
        readonly=True,
        default=lambda self: self.env.user
    )
    ngay_tao = fields.Datetime("Ngày tạo", readonly=True, default=fields.Datetime.now)
