import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List
import json

def build_plan_html(df: pd.DataFrame, config: Dict[str, Any], output_path: str = None) -> str:
    """
    生成计划预演 HTML 报表
    
    Args:
        df: 输入数据DataFrame
        config: 配置信息
        output_path: 输出文件路径
        
    Returns:
        str: 生成的HTML文件路径
    """
    # 生成输出文件路径
    if output_path is None:
        today = datetime.now().strftime("%Y%m%d")
        output_path = f"reports/plan_{today}.html"
    
    # 确保输出目录存在
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # 分析数据
    analysis = analyze_data_for_plan(df)
    
    # 生成HTML内容
    html_content = generate_html_content(df, analysis, config)
    
    # 保存HTML文件
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"[SUCCESS] Plan HTML generated: {output_path}")
    print(f"[INFO] Total rows: {len(df)}")
    print(f"[INFO] Analysis: {analysis}")
    
    return output_path

def analyze_data_for_plan(df: pd.DataFrame) -> Dict[str, Any]:
    """
    分析数据用于计划预演
    
    Args:
        df: 输入数据DataFrame
        
    Returns:
        dict: 分析结果
    """
    analysis = {
        "total_rows": len(df),
        "unique_tos": df['to_number'].nunique() if 'to_number' in df.columns else 0,
        "unique_materials": df['material'].nunique() if 'material' in df.columns else 0,
        "total_order_qty": df['order_qty'].sum() if 'order_qty' in df.columns else 0,
        "total_picked_qty": df['picked_qty'].sum() if 'picked_qty' in df.columns else 0,
        "warehouse_summary": df['site'].value_counts().to_dict() if 'site' in df.columns else {},
        "uom_summary": df['uom'].value_counts().to_dict() if 'uom' in df.columns else {}
    }
    
    # 计算差异分析
    if 'order_qty' in df.columns and 'picked_qty' in df.columns:
        df['qty_diff'] = df['order_qty'] - df['picked_qty']
        analysis['qty_diff_summary'] = {
            'equal': len(df[df['qty_diff'] == 0]),
            'over_picked': len(df[df['qty_diff'] < 0]),
            'under_picked': len(df[df['qty_diff'] > 0])
        }
    
    return analysis

def generate_html_content(df: pd.DataFrame, analysis: Dict[str, Any], config: Dict[str, Any]) -> str:
    """
    生成HTML内容
    
    Args:
        df: 输入数据DataFrame
        analysis: 分析结果
        config: 配置信息
        
    Returns:
        str: HTML内容
    """
    # 生成时间戳
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 生成数据表格HTML
    table_html = df.to_html(classes='table table-striped', table_id='data-table', escape=False)
    
    html_content = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TAWA 计划预演报表</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.datatables.net/1.11.5/css/dataTables.bootstrap5.min.css" rel="stylesheet">
    <style>
        .summary-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 20px;
        }}
        .metric-card {{
            background: white;
            border-radius: 8px;
            padding: 15px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-bottom: 15px;
        }}
        .metric-value {{
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
        }}
        .metric-label {{
            color: #666;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container-fluid">
        <div class="row">
            <div class="col-12">
                <div class="summary-card">
                    <h1>TAWA 计划预演报表</h1>
                    <p class="mb-0">生成时间: {timestamp}</p>
                    <p class="mb-0">环境: {config.get('env', 'Unknown')}</p>
                    <p class="mb-0">仓库: {config.get('warehouse_default', 'Unknown')}</p>
                </div>
            </div>
        </div>
        
        <div class="row">
            <div class="col-md-3">
                <div class="metric-card">
                    <div class="metric-value">{analysis['total_rows']}</div>
                    <div class="metric-label">总行数</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card">
                    <div class="metric-value">{analysis['unique_tos']}</div>
                    <div class="metric-label">唯一TO数</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card">
                    <div class="metric-value">{analysis['unique_materials']}</div>
                    <div class="metric-label">唯一物料数</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card">
                    <div class="metric-value">{analysis['total_order_qty']:.0f}</div>
                    <div class="metric-label">总订单数量</div>
                </div>
            </div>
        </div>
        
        <div class="row">
            <div class="col-md-3">
                <div class="metric-card">
                    <div class="metric-value">{analysis['total_picked_qty']:.0f}</div>
                    <div class="metric-label">总拣货数量</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card">
                    <div class="metric-value">{analysis.get('qty_diff_summary', {}).get('equal', 0)}</div>
                    <div class="metric-label">数量相等</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card">
                    <div class="metric-value">{analysis.get('qty_diff_summary', {}).get('over_picked', 0)}</div>
                    <div class="metric-label">超拣</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="metric-card">
                    <div class="metric-value">{analysis.get('qty_diff_summary', {}).get('under_picked', 0)}</div>
                    <div class="metric-label">欠拣</div>
                </div>
            </div>
        </div>
        
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5>数据详情</h5>
                    </div>
                    <div class="card-body">
                        {table_html}
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <script src="https://cdn.datatables.net/1.11.5/js/jquery.dataTables.min.js"></script>
    <script src="https://cdn.datatables.net/1.11.5/js/dataTables.bootstrap5.min.js"></script>
    <script>
        $(document).ready(function() {{
            $('#data-table').DataTable({{
                "language": {{
                    "url": "https://cdn.datatables.net/plug-ins/1.11.5/i18n/zh.json"
                }},
                "pageLength": 25,
                "order": [[0, "asc"]]
            }});
        }});
    </script>
</body>
</html>
"""
    
    return html_content

def generate_plan_json(df: pd.DataFrame, config: Dict[str, Any], output_path: str = None) -> str:
    """
    生成计划预演 JSON 文件
    
    Args:
        df: 输入数据DataFrame
        config: 配置信息
        output_path: 输出文件路径
        
    Returns:
        str: 生成的JSON文件路径
    """
    # 生成输出文件路径
    if output_path is None:
        today = datetime.now().strftime("%Y%m%d")
        output_path = f"reports/plan_{today}.json"
    
    # 确保输出目录存在
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # 分析数据
    analysis = analyze_data_for_plan(df)
    
    # 准备输出数据
    output_data = {
        "timestamp": datetime.now().isoformat(),
        "config": config,
        "analysis": analysis,
        "data": df.to_dict('records')
    }
    
    # 保存JSON文件
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    print(f"[SUCCESS] Plan JSON generated: {output_path}")
    
    return output_path

if __name__ == "__main__":
    import sys
    from utils.io_excel import load_yaml, read_input_df, rename_columns
    
    if len(sys.argv) < 2:
        print("Usage: python build_plan.py <input_file> [output_path]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    # 加载配置和数据
    cfg = load_yaml("config/config.yml")
    colmap = load_yaml("config/column_map.yml")
    
    # 临时修改输入路径
    cfg["excel"]["input_path"] = input_file
    
    # 读取数据
    df_raw = read_input_df(cfg, colmap)
    df = rename_columns(df_raw, colmap)
    
    # 生成HTML报表
    html_report = build_plan_html(df, cfg, output_path)
    
    # 生成JSON报表
    json_report = generate_plan_json(df, cfg)
    
    print(f"\nReports generated:")
    print(f"- HTML Report: {html_report}")
    print(f"- JSON Report: {json_report}")