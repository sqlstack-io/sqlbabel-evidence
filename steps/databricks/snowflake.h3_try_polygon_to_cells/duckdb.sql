list_transform([{text}],lambda w: CASE WHEN w IS NULL THEN NULL WHEN NOT regexp_full_match(w,'POLYGON\(\(-?[0-9]{1,3}(?:\.[0-9]{1,9})? -?[0-9]{1,3}(?:\.[0-9]{1,9})?(,-?[0-9]{1,3}(?:\.[0-9]{1,9})? -?[0-9]{1,3}(?:\.[0-9]{1,9})?){3,4}\)\)') THEN CAST(CAST('Expected a small triangular or rectangular H3 polygon' AS INTEGER) AS "NULL") ELSE
        list_transform([regexp_extract_all(w,'-?[0-9]{1,3}(?:\.[0-9]{1,9})?')::DOUBLE[]],lambda v:
        list_transform([list_slice(v,1,-1,2)],lambda x: list_transform([list_slice(v,2,-1,2)],lambda y:
        CASE WHEN v[1]<>v[-2] OR v[2]<>v[-1] OR NOT (list_min(y)>= -80 AND list_max(y)<=80 AND list_min(x)>= -170 AND list_max(x)<=170) THEN CAST(CAST('Expected a small triangular or rectangular H3 polygon' AS INTEGER) AS "NULL")
        WHEN {allow} AND len(v)=10 AND v[1]=v[7] AND v[3]=v[5] AND v[2]=v[6] AND v[4]=v[8] AND v[1]<>v[3] AND v[2]<>v[4] THEN NULL WHEN NOT (CASE WHEN len(v)=8 THEN (v[3]-v[1])*(v[6]-v[2])<>(v[5]-v[1])*(v[4]-v[2]) ELSE v[1]=v[7] AND v[3]=v[5] AND v[2]=v[4] AND v[6]=v[8] AND v[1]<>v[3] AND v[2]<>v[6] END) THEN CAST(CAST('Expected a small triangular or rectangular H3 polygon' AS INTEGER) AS "NULL")
        WHEN {level}>15 THEN NULL
        WHEN {level}=15 AND len(v)=10 AND abs(v[1]-v[3]) BETWEEN 10 AND 30 AND abs(v[2]-v[6]) BETWEEN 10 AND 30 THEN NULL
        WHEN {level}>9 OR list_max(x)-list_min(x)>0.001 OR list_max(y)-list_min(y)>0.001 THEN CAST(CAST('Expected a small triangular or rectangular H3 polygon' AS INTEGER) AS "NULL")
        ELSE to_json(h3_polygon_wkt_to_cells(w,{level})) END)[1])[1])[1] END)[1]