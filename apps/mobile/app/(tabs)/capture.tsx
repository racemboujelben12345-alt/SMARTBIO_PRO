import { StyleSheet, Text, View } from "react-native";
import { Camera, ImagePlus, ScanLine, ShieldCheck } from "lucide-react-native";
import { palette } from "../../src/theme/tokens";

export default function CaptureScreen() {
  return <View style={s.page}>
    <Text style={s.kicker}>ACQUISITION</Text><Text style={s.title}>Image capture</Text>
    <Text style={s.copy}>A guided acquisition workflow will help document image conditions before any research analysis.</Text>
    <View style={s.stage}><View style={s.scan}><ScanLine color={palette.teal} size={42}/></View><Text style={s.stageTitle}>Capture workflow not connected</Text><Text style={s.stageCopy}>Camera permissions, acquisition metadata and ROI annotation will be connected in a later integration step.</Text></View>
    <View style={s.row}><ImagePlus color={palette.teal} size={19}/><View style={{flex:1}}><Text style={s.rowTitle}>Image source</Text><Text style={s.rowCopy}>No image selected</Text></View></View>
    <View style={s.row}><ShieldCheck color={palette.blue} size={19}/><View style={{flex:1}}><Text style={s.rowTitle}>Acquisition quality</Text><Text style={s.rowCopy}>Not assessed</Text></View></View>
    <View style={s.disclaimer}><Camera color={palette.amber} size={17}/><Text style={s.disclaimerText}>This screen does not capture, upload or analyse patient images yet.</Text></View>
  </View>;
}
const s=StyleSheet.create({page:{flex:1,backgroundColor:palette.background,padding:24,gap:16},kicker:{color:palette.teal,fontSize:10,fontWeight:"800",letterSpacing:1.5,marginTop:12},title:{color:palette.text,fontSize:29,fontWeight:"900"},copy:{color:palette.muted,fontSize:13,lineHeight:20},stage:{flex:1,minHeight:250,backgroundColor:palette.surface,borderColor:palette.border,borderWidth:1,borderRadius:25,alignItems:"center",justifyContent:"center",padding:25,gap:13},scan:{width:86,height:86,borderRadius:27,backgroundColor:"rgba(72,214,194,.09)",alignItems:"center",justifyContent:"center",borderWidth:1,borderColor:"rgba(72,214,194,.22)"},stageTitle:{color:palette.text,fontSize:16,fontWeight:"800",textAlign:"center"},stageCopy:{color:palette.muted,fontSize:12,lineHeight:19,textAlign:"center",maxWidth:300},row:{flexDirection:"row",alignItems:"center",gap:13,backgroundColor:palette.surface,padding:16,borderRadius:16,borderWidth:1,borderColor:palette.border},rowTitle:{color:palette.text,fontSize:12,fontWeight:"800"},rowCopy:{color:palette.muted,fontSize:10,marginTop:4},disclaimer:{flexDirection:"row",alignItems:"center",gap:9,padding:13,backgroundColor:"rgba(242,200,121,.06)",borderRadius:14},disclaimerText:{flex:1,color:"#D6C39C",fontSize:10,lineHeight:15}});
