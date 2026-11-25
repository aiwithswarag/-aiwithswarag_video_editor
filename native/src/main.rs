//! Swarag native motion renderer, adapted from FFrames' MIT single-scene template.
//! Original framework copyright Dmitriy Kovalenko; see vendor/fframes/LICENSE.txt.
use fframes::{AudioMap, Color, Duration, FFramesContext, FontQuery, Frame, Svgr, Video,
              EncoderOptions, RenderOptions, StaticMediaProvider, animation::Easing, cli};
use fframes::cli::clap;
use std::process::ExitCode;

fframes::include_media_dir!(pub struct StudioMedia, "media");

#[derive(Debug, clap::Args)]
struct Args {
    #[arg(long, default_value="Swarag Video Director", global=true)] title: String,
    #[arg(long, default_value="@aiwithSwarag", global=true)] subtitle: String,
    #[arg(long, default_value="landscape", global=true)] format: String,
    #[arg(long, default_value_t=5.0, global=true)] seconds: f32,
}

#[derive(Debug)]
struct StudioVideo<'a, const W:usize, const H:usize> {
    media: &'a StudioMedia, title:String, subtitle:String, seconds:f32,
}

impl<const W:usize, const H:usize> Video for StudioVideo<'_,W,H> {
    const FPS:usize=30;
    const WIDTH:usize=W;
    const HEIGHT:usize=H;
    const BACKGROUND_COLOR:Color=Color::BLACK;
    fn duration(&self)->Duration<'_>{Duration::Seconds(self.seconds)}
    fn audio(&self)->AudioMap<'_>{AudioMap::none()}
    fn render_frame<'a>(&'a self, mut frame:Frame, ctx:&FFramesContext<'a,'_>)->Svgr<'a>{
        let u=W.min(H) as f32/1080.;
        let fade=frame.animate(&fframes::timeline!(at 0.0 => 0.6, animate 0.0_f32 => 1.0, Easing::EaseOut));
        let rise=frame.animate(&fframes::timeline!(at 0.0 => 0.7, animate 35.0_f32 => 0.0, Easing::EaseOut));
        let mut size=(110.*u) as usize;
        while size>20 {
            let font=FontQuery{family:"Inter",size,weight:700,..Default::default()};
            if frame.text_width(ctx,font,&self.title).is_some_and(|width|width as f32>W as f32*0.82){size-=2;}else{break;}
        }
        let x=W as f32*0.09;let y=H as f32*0.47+rise*u;
        fframes::svgr!(
          <svg xmlns="http://www.w3.org/2000/svg" viewBox={format!("0 0 {W} {H}")} width={W} height={H}>
            <rect width={W} height={H} fill="#101C30" />
            <rect x="0" y="0" width={W as f32*fade} height={6.*u} fill="#3478F6" />
            <g opacity={fade}>
              <text x={x} y={y} font-family="Inter" font-weight="700" font-size={size} fill="#F7F5EF">{self.title.as_str()}</text>
              <rect x={x} y={y+45.*u} width={100.*u} height={4.*u} fill="#D4AF62" />
              <text x={x} y={y+115.*u} font-family="Inter" font-size={34.*u} fill="#B9C5D8">{self.subtitle.as_str()}</text>
            </g>
            <text x={x} y={H as f32-75.*u} font-family="Inter" font-size={22.*u} fill="#9FAEC3">"Swarag Ravikumar"</text>
          </svg>
        )
    }
}

fn main()->ExitCode {
    let args=cli::parse::<Args>();
    if !args.app.seconds.is_finite()||args.app.seconds<0.2||args.app.seconds>3600. {eprintln!("Invalid duration");return ExitCode::FAILURE;}
    let media=StudioMedia::prepare().expect("Local fonts");
    macro_rules! render {($w:expr,$h:expr)=>{{
        let video=StudioVideo::<$w,$h>{media:&media,title:args.app.title.clone(),subtitle:args.app.subtitle.clone(),seconds:args.app.seconds};
        cli::new(&video,RenderOptions{media:Some(&media),load_system_fonts:false,
            video_encoder_options:EncoderOptions{preferred_encoder:Some("libx264"),codec_params:Some(&[("crf","18"),("preset","fast")]),..Default::default()},..Default::default()})
            .args(args).run()
    }}}
    match args.app.format.clone().as_str(){
        "landscape"=>render!(1920,1080),"vertical"=>render!(1080,1920),
        "square"=>render!(1080,1080),"portrait"=>render!(1080,1350),
        _=>{eprintln!("Unknown format");ExitCode::FAILURE}
    }
}
