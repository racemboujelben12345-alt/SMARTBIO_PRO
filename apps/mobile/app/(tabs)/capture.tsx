import { useRef, useState } from "react";
import { ActivityIndicator, Image, Pressable, StyleSheet, Text, View } from "react-native";
import { CameraView, useCameraPermissions } from "expo-camera";
import { Camera, Check, ImagePlus, RefreshCw, ShieldCheck } from "lucide-react-native";
import type { CameraView as CameraViewType } from "expo-camera";
import { palette } from "../../src/theme/tokens";

export default function CaptureScreen() {
  const [permission, requestPermission] = useCameraPermissions();
  const [photoUri, setPhotoUri] = useState<string | null>(null);
  const [capturing, setCapturing] = useState(false);
  const cameraRef = useRef<CameraViewType>(null);

  const capture = async () => {
    if (!cameraRef.current || capturing) return;
    setCapturing(true);
    try {
      const photo = await cameraRef.current.takePictureAsync({ quality: 0.9, skipProcessing: true });
      if (photo?.uri) setPhotoUri(photo.uri);
    } finally {
      setCapturing(false);
    }
  };

  if (!permission) {
    return <View style={s.center}><ActivityIndicator color={palette.teal}/><Text style={s.copy}>Preparing camera access…</Text></View>;
  }

  if (!permission.granted) {
    return <View style={s.page}>
      <Text style={s.kicker}>ACQUISITION</Text><Text style={s.title}>Image capture</Text>
      <View style={s.permissionCard}><View style={s.scan}><Camera color={palette.teal} size={34}/></View><Text style={s.stageTitle}>Camera permission required</Text><Text style={s.copy}>SMARTBIO needs camera access to capture a research image. The image remains on this device in this prototype.</Text>
        <Pressable accessibilityRole="button" onPress={requestPermission} style={s.primaryButton}><Text style={s.primaryText}>Enable camera</Text></Pressable>
      </View>
      <Text style={s.disclaimer}>Research capture only · No image is uploaded to a server.</Text>
    </View>;
  }

  return <View style={s.page}>
    <View style={s.header}><View><Text style={s.kicker}>ACQUISITION WORKSPACE</Text><Text style={s.title}>Image capture</Text></View><View style={s.localBadge}><ShieldCheck color={palette.teal} size={14}/><Text style={s.localText}>LOCAL ONLY</Text></View></View>
    <Text style={s.copy}>Frame the intended anatomical region under controlled, documented acquisition conditions.</Text>
    <View style={s.cameraFrame}>
      {photoUri ? <Image source={{uri:photoUri}} style={s.preview} resizeMode="cover"/> :
        <CameraView ref={cameraRef} style={s.camera} facing="back" mode="picture" />}
      <View pointerEvents="none" style={s.frameGuide}><View style={s.cornerTL}/><View style={s.cornerTR}/><View style={s.cornerBL}/><View style={s.cornerBR}/></View>
      {photoUri ? <View style={s.previewTag}><Check color={palette.teal} size={13}/><Text style={s.previewTagText}>LOCAL PREVIEW</Text></View> : <View style={s.cameraTag}><Text style={s.cameraTagText}>LIVE CAMERA</Text></View>}
    </View>
    <View style={s.controls}>
      {photoUri ? <Pressable accessibilityRole="button" onPress={()=>setPhotoUri(null)} style={s.secondaryButton}><RefreshCw color={palette.teal} size={17}/><Text style={s.secondaryText}>Retake</Text></Pressable> :
        <Pressable accessibilityRole="button" disabled={capturing} onPress={capture} style={s.shutterOuter}><View style={s.shutterInner}>{capturing?<ActivityIndicator color="#071421"/>:<Camera color="#071421" size={23}/>}</View></Pressable>}
      {photoUri ? <Text style={s.copy}>Image captured locally. No analysis or upload has been performed.</Text> : <Text style={s.copy}>Tap to capture · Image quality not yet assessed</Text>}
    </View>
    <View style={s.disclaimerRow}><ImagePlus color={palette.amber} size={16}/><Text style={s.disclaimer}>No patient identifier, ROI annotation or biomarker estimate is created at this stage.</Text></View>
  </View>;
}

const s=StyleSheet.create({
  page:{flex:1,backgroundColor:palette.background,padding:20,gap:13},
  center:{flex:1,backgroundColor:palette.background,alignItems:"center",justifyContent:"center",gap:12},
  header:{flexDirection:"row",alignItems:"center",justifyContent:"space-between",gap:10},
  kicker:{color:palette.teal,fontSize:9,fontWeight:"800",letterSpacing:1.5,marginTop:8},
  title:{color:palette.text,fontSize:27,fontWeight:"900",marginTop:4},
  copy:{color:palette.muted,fontSize:11,lineHeight:17},
  localBadge:{flexDirection:"row",alignItems:"center",gap:6,backgroundColor:"rgba(72,214,194,.08)",paddingHorizontal:10,paddingVertical:7,borderRadius:30,borderWidth:1,borderColor:"rgba(72,214,194,.18)"},
  localText:{color:palette.teal,fontSize:8,fontWeight:"900",letterSpacing:.8},
  permissionCard:{flex:1,minHeight:260,alignItems:"center",justifyContent:"center",padding:24,gap:15,backgroundColor:palette.surface,borderRadius:24,borderWidth:1,borderColor:palette.border},
  scan:{width:78,height:78,borderRadius:25,backgroundColor:"rgba(72,214,194,.09)",alignItems:"center",justifyContent:"center"},
  stageTitle:{color:palette.text,fontSize:16,fontWeight:"800",textAlign:"center"},
  primaryButton:{backgroundColor:palette.teal,paddingHorizontal:22,paddingVertical:13,borderRadius:14,marginTop:5},
  primaryText:{color:"#06202B",fontSize:12,fontWeight:"900"},
  cameraFrame:{flex:1,minHeight:260,maxHeight:570,borderRadius:25,overflow:"hidden",backgroundColor:"#02090F",borderWidth:1,borderColor:palette.border},
  camera:{flex:1},preview:{width:"100%",height:"100%"},
  frameGuide:{...StyleSheet.absoluteFillObject,alignItems:"center",justifyContent:"center"},
  cornerTL:{position:"absolute",top:24,left:24,width:34,height:34,borderTopWidth:2,borderLeftWidth:2,borderColor:palette.teal,borderTopLeftRadius:8},
  cornerTR:{position:"absolute",top:24,right:24,width:34,height:34,borderTopWidth:2,borderRightWidth:2,borderColor:palette.teal,borderTopRightRadius:8},
  cornerBL:{position:"absolute",bottom:24,left:24,width:34,height:34,borderBottomWidth:2,borderLeftWidth:2,borderColor:palette.teal,borderBottomLeftRadius:8},
  cornerBR:{position:"absolute",bottom:24,right:24,width:34,height:34,borderBottomWidth:2,borderRightWidth:2,borderColor:palette.teal,borderBottomRightRadius:8},
  cameraTag:{position:"absolute",top:16,alignSelf:"center",backgroundColor:"rgba(4,17,27,.72)",paddingHorizontal:11,paddingVertical:6,borderRadius:20},
  cameraTagText:{color:"#D5F7F2",fontSize:8,fontWeight:"900",letterSpacing:1},
  previewTag:{position:"absolute",top:16,left:16,flexDirection:"row",alignItems:"center",gap:5,backgroundColor:"rgba(4,17,27,.78)",paddingHorizontal:10,paddingVertical:6,borderRadius:20},
  previewTagText:{color:"#D5F7F2",fontSize:8,fontWeight:"900",letterSpacing:.8},
  controls:{alignItems:"center",justifyContent:"center",minHeight:78,gap:8},
  shutterOuter:{width:64,height:64,borderRadius:32,borderWidth:2,borderColor:palette.teal,alignItems:"center",justifyContent:"center"},
  shutterInner:{width:48,height:48,borderRadius:24,backgroundColor:palette.teal,alignItems:"center",justifyContent:"center"},
  secondaryButton:{flexDirection:"row",alignItems:"center",gap:8,paddingHorizontal:20,paddingVertical:12,borderRadius:14,backgroundColor:palette.surfaceRaised},
  secondaryText:{color:palette.teal,fontSize:12,fontWeight:"800"},
  disclaimerRow:{flexDirection:"row",alignItems:"center",gap:9,padding:12,backgroundColor:"rgba(242,200,121,.06)",borderRadius:13},
  disclaimer:{color:"#D6C39C",fontSize:9,lineHeight:14,flex:1}
});
