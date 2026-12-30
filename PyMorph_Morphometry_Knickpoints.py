from landspy import DEM, Flow, Network
import rasterio
import geopandas as gpd
from rasterio.features import shapes
from shapely.geometry import shape
from rasterio.mask import mask
from osgeo import gdal
from scipy.spatial import ConvexHull
import math as math
from osgeo import ogr, osr
import sys, os
import numpy.ma as ma
from matplotlib import cm
from matplotlib.colors import LightSource
from scipy import ndimage
import matplotlib.pyplot as plt
import shapefile as shpf
import pandas as pd
import numpy as np
from rasterio.warp import calculate_default_transform, reproject, Resampling


dem = DEM(r"F:\Program\Test\subset.tif")

dem.plot()

# Create a Flow object from an unfilled DEM

fd = Flow(dem, verbose=True)

fd.save(r"F:\Program\Test\LocalDem_fd.tif")

fac = fd.flowAccumulation()

fac.save(r"F:\Program\Test\LocalDem_fac.tif")

outlets= [76.997044, 31.719243]

# Create basins

basins = fd.drainageBasins(outlets)

# Save basins

basins.save(r"F:\Program\Test\basin.tif")

basins.plot()

net = Network(fd, 1000, gradients=False)

net.save(r"F:\Program\Test\LocalDEM.dat")

# Load a previously saved Network object

net = Network(r"F:\Program\Test\LocalDEM.dat")

net.calculateChi(0.3)

net.calculateGradients(5, "slp")

net.calculateGradients(6, "ksn")

net.save(r"F:\Program\Test\LocalDEM.dat")

# Create a vector drainage network with continous channels

net.exportShp(r"F:\Program\Test\network_con.shp", con=True)

# Create a vector drainage network with non-continous channels

net.exportShp(r"F:\Program\Test\network.shp", con=False)

# Create a raster drainage network 

streams = net.getStreams()

streams.save(r"F:\Program\Test\canales.tif")

# Create a raster drainage network ordered by strahler

streams = net.getStreamOrders()

streams.save(r"F:\Program\Test\strahler.tif")

#Raster to Vector conversion of Basin

def raster_to_shapefile(raster_path, shapefile_path):
    # Open the raster file
    with rasterio.open(raster_path) as src:
        image = src.read(1)  # Read the first band
        mask = image != src.nodata  # Mask for valid data
       
        # Extract shapes (polygons) from raster data
        results = (
            {'properties': {'value': v}, 'geometry': shape(s)}
            for s, v in shapes(image, mask=mask, transform=src.transform)
        )
       
        # Convert to GeoDataFrame
        gdf = gpd.GeoDataFrame.from_features(results, crs=src.crs)
       
        # Save to shapefile
        gdf.to_file(shapefile_path)

raster_to_shapefile(r"F:\Program\Test\basin.tif", r"F:\Program\Test\basin.shp")

#Reproject basin Shapefile
def reproject_shapefile(input_shapefile, output_shapefile):
    """
    Reprojects a shapefile from Geographic (EPSG:4326) to UTM Zone 46N (EPSG:32646).
   
    Parameters:
    - input_shapefile (str): Path to the input shapefile in Geographic coordinates.
    - output_shapefile (str): Path to save the reprojected shapefile.
    """
    # Load the shapefile
    gdf = gpd.read_file(input_shapefile)
   
    print("Original CRS:", gdf.crs)

    # Define target CRS
    target_crs = "EPSG:32646"

    # Reproject
    gdf_utm = gdf.to_crs(target_crs)

    print("Reprojected CRS:", gdf_utm.crs)

    # Save the reprojected shapefile
    gdf_utm.to_file(output_shapefile)
    print(f"Reprojected shapefile saved to: {output_shapefile}")

input_file = r"F:\Program\Test\basin.shp"
output_file = r"F:\Program\Test\dem.shp"

reproject_shapefile(input_file, output_file)

def clip_raster(raster_path, shapefile_path, output_path):
    # Read the shapefile
    shapefile = gpd.read_file(shapefile_path)
   
    # Reproject shapefile to match raster CRS if necessary
    with rasterio.open(raster_path) as src:
        if shapefile.crs != src.crs:
            shapefile = shapefile.to_crs(src.crs)
       
        # Convert geometries to GeoJSON-like format
        shapes = [feature['geometry'] for feature in shapefile.__geo_interface__['features']]
       
        # Clip the raster and set nodata
        out_image, out_transform = mask(src, shapes, crop=True, nodata=src.nodata if src.nodata is not None else -9999)
       
        # Copy the metadata and update necessary values
        out_meta = src.meta.copy()
        out_meta.update({
            "driver": "GTiff",
            "height": out_image.shape[1],
            "width": out_image.shape[2],
            "transform": out_transform,
            "nodata": src.nodata if src.nodata is not None else -9999
        })
       
        # Save the clipped raster
        with rasterio.open(output_path, "w", **out_meta) as dest:
            dest.write(out_image)
clip_raster(
    r"F:\Program\Test\subset.tif",
    r"F:\Program\Test\dem.shp",
    r"F:\Program\Test\dem.tif"
)

#Clip desired stream Shapefile From large stream Shapefile
# Paths to input and output files
input_shapefile = r"F:\Program\Test\network_con.shp"        # Shapefile to be cropped
clip_shapefile = r"F:\Program\Test\dem.shp"      # Shapefile used to clip
output_shapefile = r"F:\Program\Test\stream.shp"        # Result of the clip

# Read the shapefiles
input_gdf = gpd.read_file(input_shapefile)
clip_gdf = gpd.read_file(clip_shapefile)

# Ensure the coordinate reference systems match
if input_gdf.crs != clip_gdf.crs:
    clip_gdf = clip_gdf.to_crs(input_gdf.crs)

# Perform the clip operation
cropped_gdf = gpd.clip(input_gdf, clip_gdf)

# Save the cropped shapefile
cropped_gdf.to_file(output_shapefile)

print("Shapefile cropped successfully and saved to:", output_shapefile)


#Clip desired stream Shapefile From large stream Shapefile
# Paths to input and output files
input_shapefile1 = r"F:\Program\Test\network.shp"        # Shapefile to be cropped
clip_shapefile1 = r"F:\Program\Test\dem.shp"      # Shapefile used to clip
output_shapefile1 = r"F:\Program\Test\stream1.shp"        # Result of the clip

# Read the shapefiles
input_gdf = gpd.read_file(input_shapefile1)
clip_gdf = gpd.read_file(clip_shapefile1)

# Ensure the coordinate reference systems match
if input_gdf.crs != clip_gdf.crs:
    clip_gdf = clip_gdf.to_crs(input_gdf.crs)

# Perform the clip operation
cropped_gdf = gpd.clip(input_gdf, clip_gdf)

# Save the cropped shapefile
cropped_gdf.to_file(output_shapefile1)

print("Shapefile cropped successfully and saved to:", output_shapefile1)

# Input variables
basin_boundary_path = r"F:\Program\Test\dem.shp"
in_dem_path = r"F:\Program\Test\dem.tif"
streams = r"F:\Program\Test\stream.shp"
stream1 = r"F:\Program\Test\stream1.shp"
output_shapefile = r"F:\Program\Test\output.shp"

# Load basin and stream data (adjust file paths as needed)
basin = gpd.read_file(r"F:\Program\Test\dem.shp")
  # Basin shapefile
streams = gpd.read_file(r"F:\Program\Test\stream.shp")  # Stream network shapefile

# Ensure both the basin and streams are in a projected CRS for accurate area and length calculations
basin = basin.to_crs(epsg=3395)
streams = streams.to_crs(epsg=3395)

# Read the data into GeoDataFrames
gdf = gpd.read_file(basin_boundary_path)
#stream_gdf = gpd.read_file(prestr_path)

# Read DEM data using rasterio
with rasterio.open(in_dem_path) as src:
    dem_data = src.read(1)  # Read the first band

# Calculate basin length

# Implement the remaining morphometry calculations
# ...

# Load the polygon shapefile representing the watershed boundary
gdf = gpd.read_file(r"F:\Program\Test\dem.shp")

# Extract the geometry of the watershed boundary
watershed_boundary = gdf.geometry.iloc[0]

# Extract the exterior coordinates of the polygon
exterior_coords = list(watershed_boundary.exterior.coords)

# Calculate the convex hull of the boundary
convex_hull = ConvexHull(exterior_coords)

# Find the indices of the farthest points
index1, index2 = convex_hull.vertices[0], convex_hull.vertices[1]
for i in range(len(convex_hull.vertices)):
    for j in range(i+1, len(convex_hull.vertices)):
        d = np.linalg.norm(np.array(exterior_coords[convex_hull.vertices[i]]) - np.array(exterior_coords[convex_hull.vertices[j]]))
        if d > np.linalg.norm(np.array(exterior_coords[index1]) - np.array(exterior_coords[index2])):
            index1, index2 = convex_hull.vertices[i], convex_hull.vertices[j]

# Calculate the distance between the farthest points
distance = np.linalg.norm(np.array(exterior_coords[index1]) - np.array(exterior_coords[index2]))

print("Farthest points:", exterior_coords[index1], exterior_coords[index2])
print("Length of the basin:", distance)

Lb = round(distance/1000, 1)  # Convert to kilometers
# Calculate area and perimeter
A = round(gdf['geometry'].area.iloc[0] / 10**6, 1)  # Convert to square kilometers
gdf['A']=A

P = round(gdf['geometry'].length.iloc[0] /1000, 1)  # Convert to kilometers
gdf['P']=P

gdf['Lb'] = Lb

rast = gdal.Open(r"F:\Program\Test\dem.tif")
rast_band = rast.GetRasterBand(1)
rast_array = rast.ReadAsArray()
rast_stats = rast_band.GetStatistics( True, True )
rast_min = rast_stats[0]
rast_max = rast_stats[1]

#Dissection Index (DO)
DO=(rast_max-rast_min)/(rast_max)
DO=round(DO,3)
gdf['DO']=DO


#Basin Relief
R=rast_max-rast_min
R1=R/float(1000)
gdf['R']=R

#RELIEF RATIO
Rr=R1/float(Lb)
Rr=round(Rr,3)
gdf['Rr']=Rr

#RELATIVE RELIEF
Rp=R1/float(P)
Rp=round(Rp,3)
gdf['Rp']=Rp

#LENGTH AREA RELATION
LAr = 1.4 * (A**0.6)
LAr=round(LAr,3)
gdf['LAr']=LAr

#ROTUNDITY COEFFICIENT
Rotc =(Lb**2)*3.142857 /(4*A)
Rotc=round(Rotc,3)
gdf['Rotc']=Rotc

#MEAN BASIN WIDTH
Wb = A / Lb
Wb=round(Wb,3)
gdf['Wb']=Wb

#RELATIVE PERIMETER
REp = A/P
REp=round(REp,3)
gdf['REp']=REp

#BASIN SLOPE
Bs=R1/float(Lb)
Bs=round(Bs,3)
gdf['Bs']=Bs

#MELTON RUGGEDNESS NUMBER
sq=math.sqrt(A)
MRn=R1/float(sq)
MRn=round(MRn,3)
gdf['MRn']=MRn

#FORM FACTOR
Lb2=math.pow(Lb,2)
Ff=A/Lb2
Ff=round(Ff,3)
gdf['Ff']=Ff

#ELONGATION RATIO
num=1.128*(math.sqrt(A))
Re=num/Lb
Re=round(Re,3)
gdf['Re']=Re

#CIRCULARITY RATIO
num=4*(math.pi)*A
den=math.pow(P,2)
Rc=num/den
Rc=round(Rc,3)
gdf['Rc']=Rc

#SHAPE INDEX
SI=1/Ff
SI=round(SI,3)
gdf['SI']=SI

#LEMNISCATE RATIO
num=(math.pow(Lb,2))*3.14
K=(num/(4*A))
K=round(K,3)
gdf['K']=K

#UNIT SHAPE FACTOR
Su=Lb/(math.sqrt(A))
Su=round(Su,3)
gdf['Su']=Su

#COMPACTNESS INDEX
CI=(P/float(2*(math.sqrt((math.pi)*A))))
CI=round(CI,3)
gdf['CI']=CI

# Total Stream Length (TL) - in kilometers
streams['length_km'] = streams.geometry.length / 1000  # Convert from meters to kilometers
TL = streams['length_km'].sum()
TL=round(TL,3)
gdf['TL']=TL


# Drainage Density (Dd) = Total Stream Length / Basin Area
Dd = TL / A
Dd=round(Dd,3)
gdf['Dd']=Dd


# Convert dictionaries into individual columns per order
max_order = max(streams['order'])


# Stream Length per Order (SLo) - Sum of lengths of streams of each order
SLo = streams.groupby('order')['length_km'].sum()
SLo=round(SLo,3)


# Stream Length per Order (SLo)
for order in range(1, max_order + 1):
    gdf[f"SLo_ord{order}"] = SLo.get(order, 0)


# Mean Stream Length per Order (mSLo) = SLo / Number of streams of each order
num_streams = streams.groupby('order').size().to_dict()
mSLo = {order: SLo.loc[order] / num_streams[order] for order in SLo.index}
mSLo = {order: round(SLo.loc[order] / num_streams[order], 3) for order in SLo.index}
# Mean Stream Length per Order (mSLo)
for order in range(1, max_order + 1):
    gdf[f"mSLo_ord{order}"] = mSLo.get(order, 0)

# Number of Streams per Order (No)
No = streams.groupby('order').size().to_dict()

# Number of Streams per Order (No)
for order in range(1, max_order + 1):
    gdf[f"No_ord{order}"] = No.get(order, 0)
    
    
# Bifurcation Ratio (Rb) = Number of streams of a given order / Number of streams of next lower order
Rb = {}
for order in range(2, max(streams['order']) + 1):
    Rb[order] = No[order - 1] / No[order]
Rb={order:round(value, 3) for order, value in Rb.items()}

# Bifurcation Ratio (Rb)
for order in range(2, max_order + 1):  # Starts from order 2
    gdf[f"Rb_ord{order}"] = Rb.get(order, 0)

# Total Stream Count (TS)
TS = streams.shape[0]
TS=round(TS,3)
gdf['TS']=TS


# Mean Bifurcation Ratio (mRb)
mRb = np.mean(list(Rb.values()))
mRb=round(mRb,3)
gdf['mRb']=mRb


# Mean Stream Length (mSL)
mSL = np.mean(list(mSLo.values()))
mSL=round(mSL,3)
gdf['mSL']=mSL

# Stream Length Ratio (Rl) = Sum of lengths of streams of higher order / Sum of lengths of streams of next lower order
Rl = {}
for i in range(1, max(streams["order"])):
    higher_order_streams = streams[streams["order"] == i]["length_km"].sum()
    lower_order_streams = streams[streams["order"] == i + 1]["length_km"].sum()
    Rl[i] = higher_order_streams / lower_order_streams if lower_order_streams != 0 else 0
Rl={order: round(value, 3) for order, value in Rl.items()}

# Stream Length Ratio (Rl)
for order in range(1, max_order):  # Rl goes up to (max - 1)
    gdf[f"Rl_ord{order}"] = Rl.get(order, 0)


# Rho Coefficient (Rho) = Stream Length Ratio / Bifurcation Ratio

Rho = {}
for i in range(2, max(streams["order"]) + 1):  # Start from 2
    Rho[i] = Rl.get(i, 0) / Rb.get(i, 0) if Rb.get(i, 0) != 0 else 0
Rho={order: round(value, 3) for order, value in Rho.items()}

# Rho Coefficient (Rho)
for order in range(2, max_order + 1):
    gdf[f"Rho_ord{order}"] = Rho.get(order, 0)
    
    

# Stream Frequency (Fs) = Number of streams / Basin Area
total_streams = sum(num_streams.values())  # Total number of streams
Fs = total_streams / A
Fs=round(Fs,3)
gdf['Fs']=Fs


# Texture Ratio (Rt) = Number of first-order streams / Perimeter of the basin
# Basin perimeter (in meters)
basin_perimeter = basin.geometry.length.sum()  # in meters
num_first_order_streams = num_streams.get(1, 0)  # Number of first-order streams
Rt = num_first_order_streams / P
Rt=round(Rt,3)
gdf['Rt']=Rt


# Drainage Texture (T) = Drainage Density * Stream Frequency
T = Dd * Fs
T=round(T,3)
gdf['T']=T


# Fineness Ratio (Rf) = Total stream length / Perimeter
Rf = TL / P
Rf=round(Rf,3)
gdf['Rf']=Rf


# Relative Stream Density (Dr) = Stream Frequency / (Drainage Density)^2
Dr = Fs / (Dd ** 2)
Dr=round(Dr,3)
gdf['Dr']=Dr

# Source Density (Ds) = Number of first-order streams / Basin Area
Ds = num_first_order_streams / A
Ds=round(Ds,3)
gdf['Ds']=Ds

# Constant of Channel Maintenance (C) = 1 / Drainage Density
C = 1 / Dd if Dd != 0 else 0
C=round(C,3)
gdf['C']=C


# Length of Overland Flow (Lg) = 1 / (2 * Drainage Density)
Lg = 1 / (2 * Dd) if Dd != 0 else 0
Lg=round(Lg,3)
gdf['Lg']=Lg


# Infiltration Number (If) = Stream Frequency * Drainage Density
If = Fs * Dd
If=round(If,3)
gdf['If']=If


# Drainage Intensity (Di) = Stream Frequency / Drainage Density
Di = Fs / Dd if Dd != 0 else 0
Di=round(Di,3)
gdf['Di']=Di

# 23. Ruggedness Number (Rn) = Relief (R) * Drainage Density (Dd)
Rn = R1 * Dd if R1 != 0 else 0
Rn=round(Rn,3)
gdf['Rn']=Rn


# Transport Index (Ti) = Drainage Density * Rho Coefficient
Ti = Dd * Rho.get(2, 0)  # Use rho coefficient of first order or appropriate order
Ti=round(Ti,3)
gdf['Ti']=Ti

#Hypsometric Analysis
#Define functions
# auxiliar functions
def roundBase(x, base=5):
  return int(base * round(float(x)/base))
def roundUp(x, base=50):
  return int(base * np.ceil(float(x)/base))
def roundDown(x, base=50):
  return int(base * np.floor(float(x)/base))
def haversine(lon1, lat1, lon2, lat2, r=6371.009):
  R = r # Earth radius in kilometers
  dLat = math.radians(lat2 - lat1)
  dLon = math.radians(lon2 - lon1)
  lat1 = math.radians(lat1)
  lat2 = math.radians(lat2)
  a = math.sin(dLat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dLon/2)**2
  c = 2 * math.asin(math.sqrt(a))
  return R * c

#Define variables for shapefiles and GeoTIFF files
dataDir = r'F:\Program\Test'
mountain = 'dem'
mtn = mountain + '.shp'
tiff = mountain + '.tif'
source = 'IGBE'
ds=ogr.Open(r'F:\Program\Test\dem.shp')

#Import GeoTIFF
rast = gdal.Open(tiff)
rast_band = rast.GetRasterBand(1)
rast_array = rast.ReadAsArray()
rast_stats = rast_band.GetStatistics( True, True )
rast_min = rast_stats[0]
rast_max = rast_stats[1]

#Get GeoTransformation parameters, calculate image extents
w_lon, xdim, rot1, n_lat, rot2, ydim = rast.GetGeoTransform()
e_lon = w_lon + xdim * rast.RasterXSize
s_lat = n_lat + ydim * rast.RasterYSize

#Load shapefiles (for plotting only)
bound_5M = shpf.Reader(mtn)
bound_5M_lonlat = np.array(bound_5M.shape().points)

out_mtn = dataDir + mountain + 'dem.tif'
os.system('gdalwarp -overwrite -dstnodata -9999 -cutline %s %s %s' %(mtn, tiff, out_mtn))
 
rast_clip = gdal.Open(out_mtn)
clip_bd = rast_clip.GetRasterBand(1)
clip_array = rast_clip.ReadAsArray()
clip_mask = ma.masked_where(clip_array == -9999, clip_array)

#Set yres to a positive value Used to calculate the area of each pixel.

if ydim < 0:
  yres = ydim * -1.0

#Calculate pixel size (in km) along the N-S direction
dy = haversine(0, 0, 0, ydim, r=6371.009)

#Calculate pixel size along the E-W direction, create array with area values array with indices
rows, cols = np.indices(rast_array.shape)
nrows = rast_array.shape[0]
ncols = rast_array.shape[1]
# new array for area values
area_array = np.empty(rast_array.shape)
# nested loop to create array with area values
for row in range(nrows):
  for col in range(ncols):
      y = row
      lat = n_lat - ((y - 0.5) * yres)
      dx = haversine(0, lat, xdim, lat, r=6371.009)
      area_array[row,col] = dx * dy
     
#Get base statistics and calculate Elevation values used in hypsometric analysis
stats_clip = clip_bd.GetStatistics( True, True )
clip_min = stats_clip[0]
clip_max = stats_clip[1]
# heigh of point/contour above base of basin
clip_array_comp = ma.compressed(clip_mask)
h_clip = clip_array_comp - clip_min
# total height of basin
H_clip = clip_max - clip_min
# normalize elev for hypsometric curve
elevNorm_clip = h_clip / H_clip

#Make a masked array of cell area and calculate Area values used in hypsometric analysis
area_clip = ma.masked_where(clip_array == -9999, area_array)
# total area of basin/area
area_clip_sum = np.sum(area_clip)
# cumulative area for hypsographyc curve
area_clip_csum = np.cumsum(ma.compressed(area_clip))
# normalized area for hypsometric curve
area_norm_clip = area_clip / area_clip_sum
area_norm_csum = np.cumsum(ma.compressed(area_norm_clip))

#Plot hypsographic (absolute values) curve



plt.ylabel('Elevation')
plt.xlabel('Area km^2')
plt.title('Hypsographic curve for ' + mountain)

plt.plot(area_norm_csum[::-1], np.sort(ma.compressed(elevNorm_clip)), c='w', label=source)

plt.xlim(0.0,1.0)
plt.ylim(0.0,1.0)
plt.ylabel('Elevation: h/H')
plt.xlabel('Area: a/A')


mean_value=round(np.mean(clip_array_comp))
print(mean_value)
print(rast_min)
print(rast_max)

HI=(mean_value-rast_min)/(rast_max-rast_min)
HI=round(HI,3)
gdf['HI']=HI
HI=np.trapz(elevNorm_clip[::1], area_norm_csum[::1])
print("{:.2f}".format(HI))
plt.text(0.5, 0.1, "HI={:.2f}".format(HI), fontsize=12, color='white', ha='center', transform=plt.gca().transAxes)
fighist = mountain + '_hypsometric.pdf'

plt.savefig(fighist)


morphometric_parameters = {
    "Basin Area (A: sq. km)": A,
    
    "Basin Perimeter (P: km)": P,
    
    "Basin Length (Lb: km)": Lb,
    
    "Total Stream Length (TL: km)": TL,
    
    "Drainage Density (Dd)": Dd,
    
    "Stream Length per Order (SLo)": SLo,
    
    "Mean Stream Length per Order (mSLo)": mSLo,
    
    "Number of Streams per Order (No)": No,
    
    "Bifurcation Ratio (Rb)": Rb,
    
    "Total Stream Count (TS)": TS,
    
    "Mean Bifurcation Ratio (mRb)": mRb,
    
    "Mean Stream Length (mSL)": mSL,
    
    "Stream Length Ratio (Rl)": Rl,
    
    "Rho Coefficient (Rho)": Rho,
    
    "Stream Frequency (Fs)": Fs,
    
    "Texture Ratio (Rt)": Rt,
    
    "Drainage Texture (T)": T,
    
    "Fineness Ratio (Rf)": Rf,
    
    "Relative Stream Density (Dr)": Dr,
    
    "Source Density (Ds)": Ds,
    
    "Constant of Channel Maintenance (C)": C,
    
    "Length of Overland Flow (Lg)": Lg,
    
    "Infiltration Number (If)": If,
    
    "Drainage Intensity (Di)": Di,
    
    "Basin Relief (R)": R,
    
    "Relief Ratio (Rr)": Rr,
    
    "Relative Relief (Rp)": Rp,
    
    "Length Area Relation (LAr)": LAr,
    
    "Rotundity Coefficient (Rotc)": Rotc,
    
    "Mean Basin Width (Wb)": Wb,
    
    "Relative Perimeter (REp)": REp,
    
    "Basin Slope (Bs)": Bs,
    
    "Melton Ruggedness Number (MRn)": MRn,
    
    "Ruggedness Number (Rn)": Rn,
    
    "Form Factor (Ff)": Ff,
    
    "Elongation Ratio (Re)": Re,
    
    "Circularity Ratio (Rc)": Rc,
    
    "Shape Index (SI)": SI,
    
    "Lemniscate Ratio (K)": K,
    
    "Unit Shape Factor (Su)": Su,
    
    "Compactness Index (CI)": CI,
    
    "Transport Index (Ti)": Ti,
    
    "Dissection Index (DO)": DO,
    
    "Hypsometric Integral (HI)": HI,
}

# Print out the results
for key, value in morphometric_parameters.items():
    print(f"{key}: {value}")



print("Morphometry calculations completed.")
print("Output saved to:", output_shapefile)

# Read stream1 for Strahler order and bifurcation analysis
stream1_gdf = gpd.read_file(stream1)
stream1_gdf = stream1_gdf[['segid', 'flowto', 'strahler']].dropna()

# Convert to integers
stream1_gdf['segid'] = stream1_gdf['segid'].astype(int)
stream1_gdf['flowto'] = stream1_gdf['flowto'].astype(int)
stream1_gdf['strahler'] = stream1_gdf['strahler'].astype(int)

# Build connections dictionary
connections = {}
for _, row in stream1_gdf.iterrows():
    to_node = row['flowto']
    if to_node not in connections:
        connections[to_node] = []
    connections[to_node].append(row['segid'])

# Bifurcation ratio (Rbd)
order_counts = stream1_gdf['strahler'].value_counts().sort_index()
max_order = stream1_gdf['strahler'].max()

bifurcation_counts = []
for order in range(1, max_order):
    upstream = len(stream1_gdf[stream1_gdf['strahler'] == order])
    downstream = len(stream1_gdf[stream1_gdf['strahler'] == order + 1])
    if downstream > 0:
        bifurcation_counts.append(upstream / downstream)

Rbd = round(sum(bifurcation_counts) / len(bifurcation_counts), 3) if bifurcation_counts else 0
br = 3.2
Ri = round(br - Rbd, 3)

# Hierarchical Anomaly Number (Ga)
Ga = 0
for _, row in stream1_gdf.iterrows():
    arcid = row['segid']
    order = row['strahler']
    if arcid in connections:
        for upstream_arcid in connections[arcid]:
            upstream_order = stream1_gdf[stream1_gdf['segid'] == upstream_arcid]['strahler'].values[0]
            if upstream_order <= order - 2:
                Ga += 2**(order - 2) - 2**(upstream_order - 1)

# Calculate delta_a and dga
first_order_count = 50  # Replace with actual count if available
delta_a = round(Ga / first_order_count, 3) if first_order_count else 0
dga = round(Ga / A, 3) if A else 0

# Add anomaly metrics to basin GeoDataFrame
gdf["Rbd"] = Rbd
gdf["Ri"] = Ri
gdf["Ga"] = Ga
gdf["deltaa"] = delta_a
gdf["dga"] = dga

# Save output to shapefile
gdf.to_file(output_shapefile)
print("Morphometric and hierarchical anomaly parameters saved to:", output_shapefile)

# Print results
print("\n--- Morphometric Parameters ---")
print(f"Basin Area (A): {A} sq. km")
print(f"Basin Perimeter (P): {P} km")
print(f"Total Stream Length (TL): {TL} km")
print(f"Drainage Density (Dd): {Dd}")

print("\n--- Hierarchical Anomaly Parameters ---")
print(f"Rbd (Direct Bifurcation Ratio): {Rbd}")
print(f"Ri (Bifurcation Anomaly Index): {Ri}")
print(f"Ga (Hierarchical Anomaly Number): {Ga}")
print(f"Delta a (Δa): {delta_a}")
print(f"dga: {dga}")



"""
Knickpoint processing in pure Python (no ArcGIS)
"""

import os
import math
import warnings
from collections import deque

import geopandas as gpd
from shapely.geometry import LineString, Point
import rasterio
import numpy as np
import networkx as nx

warnings.filterwarnings("ignore", category=UserWarning)


def read_streams(path):
    gdf = gpd.read_file(path)
    if gdf.empty:
        raise RuntimeError(f"Stream file {path} is empty")
    gdf = gdf[gdf.geometry.type.isin(["LineString", "MultiLineString"])].copy()
    gdf = gdf.reset_index(drop=True)
    return gdf


def try_find_node_fields(gdf):
    candidates = [
        ("FROM_NODE", "TO_NODE"), ("FROM", "TO"), ("FNODE", "TNODE"), ("FNODE_", "TNODE_"),
        ("FROMN", "TON"), ("UPNODE", "DOWNNODE")
    ]
    lowcols = {c.lower(): c for c in gdf.columns}
    for a, b in candidates:
        if a.lower() in lowcols and b.lower() in lowcols:
            return lowcols[a.lower()], lowcols[b.lower()]
    sing_candidates = ['from_node', 'to_node', 'from', 'to', 'fnode', 'tnode', 'fromn', 'ton']
    found = {}
    for col in gdf.columns:
        if col.lower() in sing_candidates:
            found[col.lower()] = col
    if 'from_node' in found and 'to_node' in found:
        return found['from_node'], found['to_node']
    return None, None


def endpoints_from_geometry(geom):
    if geom is None:
        return None, None
    if geom.geom_type == 'LineString':
        coords = list(geom.coords)
        return coords[0], coords[-1]
    elif geom.geom_type == 'MultiLineString':
        parts = list(geom.geoms)
        if not parts:
            return None, None
        c0 = list(parts[0].coords)[0]
        c1 = list(parts[-1].coords)[-1]
        return c0, c1
    return None, None


def build_graph_from_gdf(gdf, from_field=None, to_field=None, snap_tol=None):
    G = nx.DiGraph()
    node_coord_map = {}

    def coord_to_nodeid(coord):
        x, y = coord[0], coord[1]
        if snap_tol is None:
            key = (round(x, 6), round(y, 6))
        else:
            key = (round(x / snap_tol) * snap_tol, round(y / snap_tol) * snap_tol)
        return key

    for idx, row in gdf.iterrows():
        geom = row.geometry
        fid = int(idx)
        if from_field and to_field and from_field in gdf.columns and to_field in gdf.columns:
            src = row[from_field]
            dst = row[to_field]
            G.add_node(src)
            G.add_node(dst)
            length = geom.length if geom is not None else 0.0
            G.add_edge(src, dst, fid=fid, length=length)
        else:
            p0, p1 = endpoints_from_geometry(geom)
            if p0 is None or p1 is None:
                continue
            n0 = coord_to_nodeid(p0)
            n1 = coord_to_nodeid(p1)
            node_coord_map[n0] = (p0[0], p0[1])
            node_coord_map[n1] = (p1[0], p1[1])
            length = geom.length
            G.add_node(n0)
            G.add_node(n1)
            G.add_edge(n0, n1, fid=fid, length=length)
    return G, node_coord_map



def assign_merge_ids(G):
    """
    MODIFIED ALGORITHM: Assigns MERGEIDs by recursively finding the longest
    path within the main network and every subsequent tributary network.
    """
   
    
    def assign_merge_ids_simple_trace(graph):
        edge_data = {}
        for u, v, data in graph.edges(data=True):
            edge_data[(u, v)] = {'fid': data['fid'], 'visited': False}

        mergeid_counter = 0
        fid_to_merge_map = {}
        start_nodes = [n for n in graph.nodes() if graph.in_degree(n) == 0]

        for node in start_nodes:
            for succ in graph.successors(node):
                if edge_data[(node, succ)]['visited']:
                    continue
                current_mergeid = mergeid_counter
                mergeid_counter += 1
                current_edge = (node, succ)
                while True:
                    u, v = current_edge
                    fid = edge_data[(u, v)]['fid']
                    fid_to_merge_map[fid] = current_mergeid
                    edge_data[(u, v)]['visited'] = True
                    unvisited_succs = [s for s in graph.successors(v) if not edge_data.get((v, s), {}).get('visited', True)]
                    if len(unvisited_succs) == 1:
                        current_edge = (v, unvisited_succs[0])
                    else:
                        break
       
        for edge in edge_data:
            if not edge_data[edge]['visited']:
                current_mergeid = mergeid_counter
                mergeid_counter += 1
                current_edge = edge
                while True:
                    if edge_data[current_edge]['visited']: break
                    fid = edge_data[current_edge]['fid']
                    fid_to_merge_map[fid] = current_mergeid
                    edge_data[current_edge]['visited'] = True
                    u, v = current_edge
                    unvisited_succs = [s for s in graph.successors(v) if not edge_data.get((v, s), {}).get('visited', True)]
                    if len(unvisited_succs) == 1:
                        current_edge = (v, unvisited_succs[0])
                    else:
                        break
        return fid_to_merge_map

    def get_len(u, v):
        return G.edges[(u, v)].get('length', 0.0)

    # Pre-compute the max upstream length for every node using topological sort
    try:
        sorted_nodes = list(nx.topological_sort(G))
    except nx.NetworkXUnfeasible:
        print("Warning: Stream network contains cycles, which is unexpected.")
        print("Cannot determine the longest path. Falling back to simple tributary merging.")
        return assign_merge_ids_simple_trace(G)

    node_to_max_upstream_length = {node: 0.0 for node in G.nodes()}
    for node in sorted_nodes:
        if G.in_degree(node) > 0:
            max_len = 0
            for pred in G.predecessors(node):
                path_len = node_to_max_upstream_length[pred] + get_len(pred, node)
                if path_len > max_len:
                    max_len = path_len
            node_to_max_upstream_length[node] = max_len

    # Assign merge IDs by traversing topologically again
    fid_to_merge = {}
    node_to_mergeid = {}
    mergeid_counter = 0

    for node in sorted_nodes:
        in_degree = G.in_degree(node)
       
        if in_degree == 0:  # Source node: starts a new stream
            node_to_mergeid[node] = mergeid_counter
            mergeid_counter += 1
       
        elif in_degree == 1:  # Simple continuation: inherits ID
            pred = list(G.predecessors(node))[0]
            node_to_mergeid[node] = node_to_mergeid[pred]
       
        else:  # Confluence: inherits ID from the longest upstream path
            # For each incoming path, find its total upstream length to this point.
            path_lengths = {
                pred: node_to_max_upstream_length[pred] + get_len(pred, node)
                for pred in G.predecessors(node)
            }
            # The main channel is the one with the maximum upstream length.
            main_pred = max(path_lengths, key=path_lengths.get)
           
            # The stream continues the MERGEID of the main channel.
            node_to_mergeid[node] = node_to_mergeid[main_pred]

        # Assign the determined MERGEID to all outgoing edges
        for succ in G.successors(node):
            fid = G.edges[(node, succ)]['fid']
            fid_to_merge[fid] = node_to_mergeid[node]
           
    return fid_to_merge



def dissolve_by_mergeid(gdf, fid_to_merge, out_path):
    gdf2 = gdf.copy()
    gdf2['MERGEID_TMP'] = gdf2.index.map(lambda i: fid_to_merge.get(int(i), -1))
    merged = gdf2.dissolve(by='MERGEID_TMP', as_index=False)
    merged = merged.drop(columns=[c for c in merged.columns if c.startswith('Unnamed')], errors='ignore')
    merged.to_file(out_path)
    return merged


def interpolate_z_to_lines(gdf_lines, dem_path, snap_tol=None):
    new_rows = []
    with rasterio.open(dem_path) as src:
        for idx, row in gdf_lines.iterrows():
            geom = row.geometry
            coords = []
            if geom.geom_type == 'LineString':
                coords = list(geom.coords)
            elif geom.geom_type == 'MultiLineString':
                for part in geom.geoms:
                    coords.extend(list(part.coords))
           
            pts = [(c[0], c[1]) for c in coords]
            zs = []
            for (x, y) in pts:
                try:
                    for val in src.sample([(x, y)]):
                        z = val[0]
                        zs.append(float(z) if z is not None else np.nan)
                except Exception:
                    zs.append(np.nan)
           
            coords3d = [(pt[0], pt[1], z) for pt, z in zip(pts, zs)]
            length = row.geometry.length
            new_rows.append((idx, coords3d, length))

    gdf = gdf_lines.copy()
    gdf['coords3d'] = None
    gdf['length_calc'] = 0.0
    for idx, coords3d, length in new_rows:
        gdf.at[idx, 'coords3d'] = coords3d
        gdf.at[idx, 'length_calc'] = length
    return gdf


def dist_xy(x1, y1, x2, y2):
    """Euclidean distance between two XY points (same as ArcGIS Dist())."""
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)


def compute_anomalies_for_line(coords3d, const_equidist):
    """
    Implements the ArcGIS KnickpointFinder RDE algorithm as in 'code 1'.
    coords3d : list of (x,y,z) vertices (in downstream order expected by your pipeline)
    const_equidist : contour interval (same unit as z)
    Returns a list of anomaly dicts with keys: x,y,z,SL,SER,ratio,AnomalyOrd
    """
    anomalies = []
    if not coords3d or len(coords3d) < 2:
        return anomalies

    # upstream (start) and downstream (end) elevations
    z_start = coords3d[0][2]
    z_end = coords3d[-1][2]

    # compute planimetric length along the line (sum of XY distances)
    comp_len = 0.0
    for i in range(1, len(coords3d)):
        x0, y0, _ = coords3d[i - 1]
        x1, y1, _ = coords3d[i]
        comp_len += dist_xy(x0, y0, x1, y1)
    length = max(comp_len, 1e-8)

    
    log_len = math.log(max(length, 1e-4))
    denom = max(0.0001, log_len)
    SER = (z_start - z_end) / denom

    # initialize variables following the ArcGIS logic
    ValorPixelMontante = z_start   
    PontoX = -1
    PontoY = -1
    CompSegmento = 0.0
    ExtNascente = 0.0

    v = 0
    while v < len(coords3d):
        x, y, z = coords3d[v]

        # if SER < 1 the algorithm terminates early for that feature
        if SER < 1:
            break

        # set candidate point when half-contour drop is first exceeded
        if (ValorPixelMontante - z) >= (const_equidist / 2.0) and PontoX == -1 and PontoY == -1:
            PontoX = x
            PontoY = y

        # when a full contour drop is exceeded, compute SL and check anomaly
        if (ValorPixelMontante - z) >= const_equidist:
            # SL computation guarded for zero division
            if CompSegmento <= 1e-8:
                SL = 0.0
            else:
                SL = ((ValorPixelMontante - z) / (CompSegmento)) * (ExtNascente)

            ratio = SL / max(0.0001, SER)
            if ratio >= 2:
                anomalies.append({
                    'x': PontoX,
                    'y': PontoY,
                    'z': z,
                    'SL': SL,
                    'SER': SER,
                    'ratio': ratio,
                    'AnomalyOrd': 1 if ratio >= 10 else 2
                })

            # reset for next segment portion (exactly like the ArcGIS code)
            ValorPixelMontante = z
            CompSegmento = 0.0
            PontoX = -1
            PontoY = -1

        # advance index
        v += 1

        
        if v == len(coords3d) - 1:
            break
        elif v < len(coords3d):
            # accumulate segment length for next iterations
            x0, y0, _ = coords3d[v - 1]
            x1, y1, _ = coords3d[v]
            segd = dist_xy(x0, y0, x1, y1)
            CompSegmento += segd
            ExtNascente += segd

    return anomalies


def extract_anomalies(gdf3d, contour_interval):
    records = []
    for idx, row in gdf3d.iterrows():
        coords3d = row.get('coords3d')
        if coords3d is None:
            continue
        anoms = compute_anomalies_for_line(coords3d, contour_interval)
        for a in anoms:
            rec = a.copy()
            rec['source_fid'] = int(idx)
            records.append(rec)
           
    if not records:
        return gpd.GeoDataFrame(columns=['SL', 'SER', 'ratio', 'AnomalyOrd', 'source_fid'],
                                geometry='geometry', crs=gdf3d.crs)
   
    pts = [Point(r['x'], r['y']) for r in records]
    df = gpd.GeoDataFrame(records, geometry=pts, crs=gdf3d.crs)
    return df[['SL', 'SER', 'ratio', 'AnomalyOrd', 'source_fid', 'geometry']]


def save_3d_streams_as_wkb(gdf3d, out_path):
    out_rows = []
    for idx, row in gdf3d.iterrows():
        coords3d = row.get('coords3d')
        if coords3d is None:
            continue
        try:
            valid_coords = [(x, y, z) for x, y, z in coords3d if all(map(math.isfinite, [x, y, z]))]
            if len(valid_coords) < 2: continue
            line3d = LineString(valid_coords)
        except Exception:
            valid_coords_2d = [(x, y) for x, y, z in coords3d if all(map(math.isfinite, [x, y]))]
            if len(valid_coords_2d) < 2: continue
            line3d = LineString(valid_coords_2d)
       
        out_rows.append({'geometry': line3d})

    if not out_rows:
        return gpd.GeoDataFrame(columns=['geometry'], crs=gdf3d.crs)

    out_gdf = gpd.GeoDataFrame(out_rows, crs=gdf3d.crs)
    out_gdf.to_file(out_path)
    return out_gdf


def main(stream_shp, dem_tif, basin_shp, contour_interval, output_folder, snap_tol=None):
    os.makedirs(output_folder, exist_ok=True)
    print("Reading stream shapefile...")
    streams = read_streams(stream_shp)
    print(f"Found {len(streams)} stream segments")

    from_field, to_field = try_find_node_fields(streams)
    if from_field and to_field:
        print(f"Using node fields: {from_field}, {to_field}")
    else:
        print("No explicit node fields found. Deriving nodes from geometry endpoints.")

    G, node_coord_map = build_graph_from_gdf(streams, from_field, to_field, snap_tol=snap_tol)
    print(f"Graph built: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

    print("Assigning merge ids to identify longest streams hierarchically...")
    fid_to_merge = assign_merge_ids(G)
    merged_path = os.path.join(output_folder, "merged_streams.shp")
    merged = dissolve_by_mergeid(streams, fid_to_merge, merged_path)
    print(f"Merged streams saved to: {merged_path}")

    print("Interpolating DEM Z values onto original stream vertices (3D network)...")
    streams_3d = interpolate_z_to_lines(streams, dem_tif, snap_tol=snap_tol)
    streams_3d_path = os.path.join(output_folder, "streams_with_coords3d.shp")
    save_3d_streams_as_wkb(streams_3d, streams_3d_path)
    print(f"3D streams saved to: {streams_3d_path}")

    print("Computing anomalies...")
    anomalies_gdf = extract_anomalies(streams_3d, contour_interval)
    anomalies_path = os.path.join(output_folder, "knickpoint_anomalies.shp")
    if not anomalies_gdf.empty:
        anomalies_gdf.to_file(anomalies_path)
        print(f"Anomalies saved to: {anomalies_path} (count: {len(anomalies_gdf)})")
    else:
        print("No anomalies detected. Empty shapefile created.")
        empty = gpd.GeoDataFrame(columns=['SL', 'SER', 'ratio', 'AnomalyOrd', 'source_fid'],
                                 geometry=[], crs=streams.crs)
        empty.to_file(anomalies_path)

    print("All done.")
    return {
        'output_coming': merged_path,
        'streams_3d': streams_3d_path,
        'anomalies': anomalies_path
    }


#Reproject basin Shapefile
def reproject_shapefile(input_shapefile, output_shapefile):
    """
    Reprojects a shapefile from Geographic (EPSG:4326) to UTM Zone 46N (EPSG:32646).
   
    Parameters:
    - input_shapefile (str): Path to the input shapefile in Geographic coordinates.
    - output_shapefile (str): Path to save the reprojected shapefile.
    """
    # Load the shapefile
    gdf = gpd.read_file(input_shapefile)
   
    print("Original CRS:", gdf.crs)

    # Define target CRS
    target_crs = "EPSG:32646"

    # Reproject
    gdf_utm = gdf.to_crs(target_crs)

    print("Reprojected CRS:", gdf_utm.crs)

    # Save the reprojected shapefile
    gdf_utm.to_file(output_shapefile)
    print(f"Reprojected shapefile saved to: {output_shapefile}")


input_file = r"F:\Program\Test\stream1.shp"
output_file = r"F:\Program\Test\stream1re.shp"

reproject_shapefile(input_file, output_file)


import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling

def reproject_raster_utm46n(input_raster, output_raster):
    """
    Reprojects a GeoTIFF raster to UTM Zone 46N (EPSG:32646)

    Parameters
    ----------
    input_raster : str
        Path to input raster (e.g., EPSG:4326)
    output_raster : str
        Path to output reprojected raster
    """

    dst_crs = {
        'proj': 'utm',
        'zone': 46,
        'datum': 'WGS84',
        'units': 'm',
        'no_defs': True
        }# UTM Zone 46N

    with rasterio.open(input_raster) as src:
        transform, width, height = calculate_default_transform(
            src.crs,
            dst_crs,
            src.width,
            src.height,
            *src.bounds
        )

        profile = src.profile.copy()
        profile.update({
            "crs": dst_crs,
            "transform": transform,
            "width": width,
            "height": height
        })

        with rasterio.open(output_raster, "w", **profile) as dst:
            for i in range(1, src.count + 1):
                reproject(
                    source=rasterio.band(src, i),
                    destination=rasterio.band(dst, i),
                    src_transform=src.transform,
                    src_crs=src.crs,
                    dst_transform=transform,
                    dst_crs=dst_crs,
                    resampling=Resampling.bilinear  
                )

    print("Reprojection completed successfully!")
input_raster = r"F:\Program\Test\dem.tif"
output_raster = r"F:\Program\Test\demre.tif"

reproject_raster_utm46n(input_raster, output_raster)

# ------------------  SET YOUR PATHS HERE  ------------------ #
if __name__ == '__main__':
    stream_shp = r"F:\Program\Test\stream1re.shp"
    dem_tif = r"F:\Program\Test\demre.tif"
    basin_shp = None
    contour_val = 150.0
    output_dir = r"F:\Program\Test\Knickpoints_output_folder"
    

    main(stream_shp, dem_tif, basin_shp, contour_val, output_dir)
